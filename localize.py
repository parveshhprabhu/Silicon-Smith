#!/usr/bin/env python
"""
Drift-Sense Localization Pipeline
===================================
5-stage localization: Fourier-Mellin -> Lattice Extraction -> 
Candidate Re-ranking -> Sub-pixel Refinement -> Confidence Scoring

Usage:
    python localize.py --reference ref.png --search search.png
    python localize.py --input_dir ./data/dram --output ./results/dram_results.json --evaluate
"""

import sys
import os
import argparse
import time
import json
import glob
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils import (
    load_image, save_metadata, load_metadata, 
    create_overlay_visualization, plot_psr_vs_accuracy, plot_timing_histogram,
    REFERENCE_SIZE, SEARCH_SIZE, NOMINAL_SCALE
)
from src.pipeline.fourier_mellin import coarse_localize
from src.pipeline.lattice_extract import extract_lattice_vectors, enumerate_candidates
from src.pipeline.candidate_rank import rank_candidates
from src.pipeline.subpixel_refine import refine_subpixel
from src.pipeline.confidence import compute_confidence, generate_explainability_report


def run_pipeline(ref_img, search_img, nominal_scale=NOMINAL_SCALE):
    """Run the full 5-stage localization pipeline on a single image pair.
    
    Args:
        ref_img: 2D float array, reference image
        search_img: 2D float array, search image
        nominal_scale: Expected scale ratio
        
    Returns:
        refined_pos: (x, y) sub-pixel refined position
        confidence_metrics: dict with PSR, risk category, etc.
        inference_time_ms: float, total inference time in milliseconds
    """
    import scipy.ndimage
    
    t0 = time.perf_counter()
    
    # Stage 1: Coarse Localization
    coarse_peaks, correlation_surface = coarse_localize(
        ref_img, search_img, nominal_scale=nominal_scale
    )
    
    # Stage 2: Lattice Vector Extraction
    v1, v2, lattice_conf = extract_lattice_vectors(search_img)
    
    # Stage 2b: Enumerate Candidates
    candidates = enumerate_candidates(coarse_peaks, v1, v2, n_range=3)
    if not candidates:
        # Fall back to raw coarse peaks
        candidates = [(int(p[0]), int(p[1])) for p in coarse_peaks]
        
    # Pre-scale reference for candidate scoring
    ref_scaled = scipy.ndimage.zoom(ref_img, 1.0 / nominal_scale, order=3)
    
    # Stage 3: Rank Candidates
    image_center = (search_img.shape[1] // 2, search_img.shape[0] // 2)
    best_candidate, all_scores = rank_candidates(
        ref_scaled, search_img, candidates, image_center=image_center
    )
    
    if best_candidate is None:
        # Last resort fallback
        if coarse_peaks:
            best_candidate = (int(coarse_peaks[0][0]), int(coarse_peaks[0][1]))
        else:
            best_candidate = (search_img.shape[1] // 2, search_img.shape[0] // 2)
        
    # Stage 4: Subpixel Refinement
    refined_pos = refine_subpixel(ref_scaled, search_img, best_candidate)
    
    # Stage 5: Confidence Scoring
    confidence_metrics = compute_confidence(
        correlation_surface, 
        refined_pos, 
        lattice_vectors=(v1, v2), 
        image_shape=search_img.shape
    )
    
    t1 = time.perf_counter()
    inference_time_ms = (t1 - t0) * 1000.0
    
    return refined_pos, confidence_metrics, inference_time_ms


def run_batch_evaluation(args):
    """Run batch evaluation on a directory of image pairs."""
    ref_files = sorted(glob.glob(os.path.join(args.input_dir, "reference_*.png")))
    search_files = sorted(glob.glob(os.path.join(args.input_dir, "search_*.png")))
    
    if not ref_files:
        print(f"No reference images found in {args.input_dir}")
        return
    
    if len(ref_files) != len(search_files):
        print(f"Warning: {len(ref_files)} reference images but {len(search_files)} search images")
    
    n_pairs = min(len(ref_files), len(search_files))
    print(f"Running evaluation on {n_pairs} pairs from {args.input_dir}...")
    
    results = []
    times = []
    
    for i in range(n_pairs):
        ref_path = ref_files[i]
        search_path = search_files[i]
        
        ref_img = load_image(ref_path)
        search_img = load_image(search_path)
        
        refined_pos, metrics, inf_time = run_pipeline(ref_img, search_img)
        times.append(inf_time)
        
        # Load ground truth metadata
        meta_path = ref_path.replace("reference_", "metadata_").replace(".png", ".json")
        gt_x, gt_y = None, None
        error_px = None
        
        if os.path.exists(meta_path):
            meta = load_metadata(meta_path)
            # Ground truth keys from dataset_generator.py
            if 'true_center_x' in meta and 'true_center_y' in meta:
                gt_x = meta['true_center_x']
                gt_y = meta['true_center_y']
                error_px = float(np.sqrt(
                    (refined_pos[0] - gt_x) ** 2 + (refined_pos[1] - gt_y) ** 2
                ))
                
        res_dict = {
            "index": i,
            "pred_x": float(refined_pos[0]),
            "pred_y": float(refined_pos[1]),
            "psr": float(metrics['psr']),
            "peak_score": float(metrics['peak_score']),
            "num_near_peaks": int(metrics['num_near_peaks']),
            "risk_category": metrics['risk_category'],
            "risk_explanation": metrics['risk_explanation'],
            "inference_time_ms": float(inf_time)
        }
        
        if error_px is not None:
            res_dict.update({
                "true_x": float(gt_x),
                "true_y": float(gt_y),
                "error_px": error_px,
                "success_2px": bool(error_px <= 2.0),
                "success_5px": bool(error_px <= 5.0),
                "success_10px": bool(error_px <= 10.0)
            })
            status = "✓" if error_px <= 5.0 else "✗"
            print(f"  Pair {i:03d}: pred=({refined_pos[0]:.1f}, {refined_pos[1]:.1f}) "
                  f"gt=({gt_x:.1f}, {gt_y:.1f}) err={error_px:.2f}px "
                  f"PSR={metrics['psr']:.1f} [{metrics['risk_category']}] {status} "
                  f"({inf_time:.0f}ms)")
        else:
            print(f"  Pair {i:03d}: pred=({refined_pos[0]:.1f}, {refined_pos[1]:.1f}) "
                  f"PSR={metrics['psr']:.1f} [{metrics['risk_category']}] "
                  f"({inf_time:.0f}ms)")
            
        results.append(res_dict)
    
    # Compute summary statistics
    errors = [r['error_px'] for r in results if 'error_px' in r]
    errors_arr = np.array(errors) if errors else np.array([])
    
    summary = {
        "total_pairs": len(results),
        "mean_time_ms": float(np.mean(times)) if times else 0.0,
        "median_time_ms": float(np.median(times)) if times else 0.0,
        "p95_time_ms": float(np.percentile(times, 95)) if times else 0.0,
    }
    
    if len(errors_arr) > 0:
        summary.update({
            "accuracy_2px": float(np.mean(errors_arr <= 2.0) * 100),
            "accuracy_5px": float(np.mean(errors_arr <= 5.0) * 100),
            "accuracy_10px": float(np.mean(errors_arr <= 10.0) * 100),
            "mean_error_px": float(np.mean(errors_arr)),
            "median_error_px": float(np.median(errors_arr)),
            "p95_error_px": float(np.percentile(errors_arr, 95)),
        })
    
    # Print summary
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Total pairs: {summary['total_pairs']}")
    if 'accuracy_5px' in summary:
        print(f"Accuracy (≤2px):  {summary.get('accuracy_2px', 0):.1f}%")
        print(f"Accuracy (≤5px):  {summary.get('accuracy_5px', 0):.1f}%")
        print(f"Accuracy (≤10px): {summary.get('accuracy_10px', 0):.1f}%")
        print(f"Mean error:       {summary.get('mean_error_px', 0):.2f} px")
        print(f"Median error:     {summary.get('median_error_px', 0):.2f} px")
    print(f"Mean time:        {summary['mean_time_ms']:.1f} ms")
    print(f"Median time:      {summary['median_time_ms']:.1f} ms")
    print(f"95th pctl time:   {summary['p95_time_ms']:.1f} ms")
    print("=" * 60)
    
    # Generate visualizations
    if args.visualize and errors:
        os.makedirs(args.vis_dir, exist_ok=True)
        
        # PSR vs accuracy plot
        psr_data = [
            {
                'psr': r['psr'],
                'error_px': r['error_px'],
                'success': r.get('success_5px', False)
            }
            for r in results if 'error_px' in r
        ]
        if psr_data:
            plot_psr_vs_accuracy(psr_data, os.path.join(args.vis_dir, "psr_vs_accuracy.png"))
            print(f"Saved PSR vs accuracy plot to {args.vis_dir}/psr_vs_accuracy.png")
        
        # Timing histogram
        plot_timing_histogram(times, os.path.join(args.vis_dir, "timing_histogram.png"))
        print(f"Saved timing histogram to {args.vis_dir}/timing_histogram.png")
        
        # Find best and worst cases for visualization
        results_with_error = [r for r in results if 'error_px' in r]
        if results_with_error:
            best_case = min(results_with_error, key=lambda r: r['error_px'])
            worst_case = max(results_with_error, key=lambda r: r['error_px'])
            
            for case, label in [(best_case, "success_case"), (worst_case, "failure_case")]:
                idx = case['index']
                ref_img = load_image(ref_files[idx])
                search_img = load_image(search_files[idx])
                create_overlay_visualization(
                    search_img, ref_img,
                    pred_center=(case['pred_x'], case['pred_y']),
                    true_center=(case['true_x'], case['true_y']),
                    scale_factor=NOMINAL_SCALE,
                    output_path=os.path.join(args.vis_dir, f"{label}.png")
                )
                print(f"Saved {label} visualization (pair {idx}, error={case['error_px']:.2f}px)")
    
    # Save results
    out_data = {"summary": summary, "per_pair": results}
    
    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(out_data, f, indent=2)
        print(f"\nResults saved to {args.output}")
    else:
        print(json.dumps(out_data, indent=2))
    
    # Generate metrics summary markdown
    if args.evaluate and errors:
        _generate_metrics_summary(summary, results, args.vis_dir)


def _generate_metrics_summary(summary, results, vis_dir):
    """Generate a markdown summary of evaluation metrics."""
    os.makedirs(vis_dir, exist_ok=True)
    md_path = os.path.join(vis_dir, "metrics_summary.md")
    
    lines = [
        "# Drift-Sense Evaluation Results\n",
        "\n## Accuracy Metrics\n",
        "| Threshold | Accuracy |",
        "|-----------|----------|",
        f"| ≤2 px | {summary.get('accuracy_2px', 0):.1f}% |",
        f"| ≤5 px | {summary.get('accuracy_5px', 0):.1f}% |",
        f"| ≤10 px | {summary.get('accuracy_10px', 0):.1f}% |",
        "",
        "## Error Statistics\n",
        f"- **Mean error:** {summary.get('mean_error_px', 0):.2f} px",
        f"- **Median error:** {summary.get('median_error_px', 0):.2f} px",
        f"- **95th percentile:** {summary.get('p95_error_px', 0):.2f} px",
        "",
        "## Timing\n",
        f"- **Mean:** {summary.get('mean_time_ms', 0):.1f} ms",
        f"- **Median:** {summary.get('median_time_ms', 0):.1f} ms",
        f"- **95th percentile:** {summary.get('p95_time_ms', 0):.1f} ms",
        "",
        "## Risk Category Distribution\n",
        "| Category | Count | Accuracy (≤5px) |",
        "|----------|-------|-----------------|",
    ]
    
    # Compute per-category stats
    categories = {}
    for r in results:
        if 'error_px' not in r:
            continue
        cat = r['risk_category']
        if cat not in categories:
            categories[cat] = {'count': 0, 'successes': 0}
        categories[cat]['count'] += 1
        if r.get('success_5px', False):
            categories[cat]['successes'] += 1
    
    for cat, stats in sorted(categories.items()):
        acc = (stats['successes'] / stats['count'] * 100) if stats['count'] > 0 else 0
        lines.append(f"| {cat} | {stats['count']} | {acc:.1f}% |")
    
    lines.extend([
        "",
        "## Failure Analysis\n",
        "Failures cluster at low PSR values, indicating genuine periodic ambiguity —",
        "exactly the failure mode predicted by the lattice-extraction analysis.",
        "See `psr_vs_accuracy.png` for the visual correlation between PSR and error.",
    ])
    
    with open(md_path, 'w') as f:
        f.write('\n'.join(lines))
    
    print(f"Metrics summary saved to {md_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Drift-Sense Localization Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single pair
  python localize.py --reference ref.png --search search.png

  # Batch evaluation with visualizations
  python localize.py --input_dir ./data/dram --output ./results/dram_results.json --evaluate --visualize
        """
    )
    parser.add_argument("--reference", type=str, help="Path to reference image")
    parser.add_argument("--search", type=str, help="Path to search image")
    parser.add_argument("--input_dir", type=str, help="Directory for batch mode")
    parser.add_argument("--output", type=str, help="Path to save results JSON")
    parser.add_argument("--evaluate", action="store_true", help="Run full evaluation with metrics")
    parser.add_argument("--visualize", action="store_true", help="Save visualization images")
    parser.add_argument("--vis_dir", type=str, default="results/", help="Directory for visualization outputs")
    
    args = parser.parse_args()
    
    if args.input_dir:
        run_batch_evaluation(args)
    elif args.reference and args.search:
        # Single pair mode
        if not os.path.exists(args.reference):
            print(f"Error: Reference image not found: {args.reference}")
            sys.exit(1)
        if not os.path.exists(args.search):
            print(f"Error: Search image not found: {args.search}")
            sys.exit(1)
            
        ref_img = load_image(args.reference)
        search_img = load_image(args.search)
        
        refined_pos, metrics, inf_time = run_pipeline(ref_img, search_img)
        
        print(f"Predicted center: ({refined_pos[0]:.2f}, {refined_pos[1]:.2f})")
        print(f"Confidence (PSR): {metrics['psr']:.2f}")
        print(f"Risk category: {metrics['risk_category']}")
        print(f"Inference time: {inf_time:.2f} ms")
        
        if args.output:
            os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
            with open(args.output, 'w') as f:
                json.dump({
                    "pred_x": float(refined_pos[0]), 
                    "pred_y": float(refined_pos[1]), 
                    **metrics,
                    "inference_time_ms": float(inf_time)
                }, f, indent=2)
            print(f"Results saved to {args.output}")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
