#!/usr/bin/env python
"""
Drift-Sense Synthetic Dataset Generator
========================================
Generates paired reference/search SEM images for DRAM or FinFET layouts
with physically-grounded noise, edge effects, and degradation.

Usage:
    python dataset_generator.py --style dram --count 30 --output ./data/dram --difficulty 0.5 --seed 42
    python dataset_generator.py --style finfet --count 30 --output ./data/finfet --difficulty 0.7 --seed 123
"""

import argparse
import os
import json
import numpy as np
from PIL import Image

from src.utils import REFERENCE_SIZE, SEARCH_SIZE, FULL_RES_SIZE, NOMINAL_SCALE, save_image, save_metadata
from src.generator.noise_model import apply_noise
from src.generator.edge_effects import apply_edge_brightening
from src.generator.degradation import sample_degradation_params, apply_degradation
from src.generator.dram_layout import generate_dram_layout
from src.generator.finfet_layout import generate_finfet_layout

def main():
    parser = argparse.ArgumentParser(description="Drift-Sense Synthetic Dataset Generator")
    parser.add_argument('--style', choices=['dram', 'finfet'], required=True, help="Style of layout to generate")
    parser.add_argument('--count', type=int, default=30, help="Number of pairs to generate")
    parser.add_argument('--output', type=str, required=True, help="Output directory")
    parser.add_argument('--difficulty', type=float, default=0.5, help="Noise/degradation difficulty 0.0-1.0")
    parser.add_argument('--seed', type=int, default=42, help="Random seed")
    parser.add_argument('--search_noise_multiplier', type=float, default=1.5, help="How much noisier the search image is vs reference")
    
    args = parser.parse_args()
    
    os.makedirs(args.output, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    
    config = vars(args)
    with open(os.path.join(args.output, 'dataset_config.json'), 'w') as f:
        json.dump(config, f, indent=4)
        
    print(f"Generating {args.count} {args.style} pairs to {args.output}...")
    
    for i in range(args.count):
        print(f"Processing pair {i+1}/{args.count}...")
        
        # 1. Generate full-res layout
        if args.style == 'dram':
            pitch_x = 80.0
            pitch_y = 60.0
            layout = generate_dram_layout(FULL_RES_SIZE, FULL_RES_SIZE, pitch_x=pitch_x, pitch_y=pitch_y, rng=rng)
        else:
            pitch_x = 30.0
            pitch_y = 30.0 # Placeholder
            layout = generate_finfet_layout(FULL_RES_SIZE, FULL_RES_SIZE, fin_pitch=pitch_x, rng=rng)
            
        # 2. Apply edge brightening to the full-res layout
        layout = apply_edge_brightening(layout)
        
        # 3. Randomly select reference region
        half_ref = REFERENCE_SIZE // 2
        crop_center_x = rng.integers(half_ref, FULL_RES_SIZE - half_ref)
        crop_center_y = rng.integers(half_ref, FULL_RES_SIZE - half_ref)
        
        # 4. Crop reference patch
        ref_crop = layout[crop_center_y - half_ref : crop_center_y + half_ref, 
                          crop_center_x - half_ref : crop_center_x + half_ref].copy()
                          
        # 5. Sample degradation params
        ref_params = sample_degradation_params(rng, difficulty=args.difficulty)
        search_params = sample_degradation_params(rng, difficulty=args.difficulty)
        
        # 6. Apply degradation to reference
        ref_degraded = apply_degradation(ref_crop, 
                                        blur_sigma=ref_params['blur_sigma'],
                                        rotation_deg=ref_params['rotation_deg'],
                                        contrast_gain=ref_params['contrast_gain'],
                                        brightness_offset=ref_params['brightness_offset'])
                                        
        # 7. Apply noise to reference
        ref_noisy = apply_noise(ref_degraded, difficulty=args.difficulty, rng=rng)
        
        # 8. Build search image: resize full layout using PIL LANCZOS
        # layout is [0, 1] float32, convert to uint8 for PIL
        layout_uint8 = (layout * 255).astype(np.uint8)
        img = Image.fromarray(layout_uint8)
        
        # Calculate search image size considering scale jitter
        target_size = int(SEARCH_SIZE * search_params['scale_jitter'])
        img_resized = img.resize((target_size, target_size), Image.LANCZOS)
        
        # Crop or pad back to SEARCH_SIZE to keep dimensions consistent
        search_img_array = np.array(img_resized, dtype=np.float32) / 255.0
        
        final_search = np.zeros((SEARCH_SIZE, SEARCH_SIZE), dtype=np.float32)
        start_y = (search_img_array.shape[0] - SEARCH_SIZE) // 2
        start_x = (search_img_array.shape[1] - SEARCH_SIZE) // 2
        
        if start_y >= 0 and start_x >= 0:
            final_search = search_img_array[start_y:start_y+SEARCH_SIZE, start_x:start_x+SEARCH_SIZE]
        else:
            # Need padding (jitter < 1.0)
            pad_y = -start_y if start_y < 0 else 0
            pad_x = -start_x if start_x < 0 else 0
            
            src_y_start = max(0, start_y)
            src_x_start = max(0, start_x)
            
            dst_y_start = pad_y
            dst_x_start = pad_x
            
            copy_h = min(SEARCH_SIZE - dst_y_start, search_img_array.shape[0] - src_y_start)
            copy_w = min(SEARCH_SIZE - dst_x_start, search_img_array.shape[1] - src_x_start)
            
            final_search[dst_y_start:dst_y_start+copy_h, dst_x_start:dst_x_start+copy_w] = \
                search_img_array[src_y_start:src_y_start+copy_h, src_x_start:src_x_start+copy_w]
        
        # 10. Apply degradation to search image
        search_degraded = apply_degradation(final_search,
                                            blur_sigma=search_params['blur_sigma'],
                                            rotation_deg=search_params['rotation_deg'],
                                            contrast_gain=search_params['contrast_gain'],
                                            brightness_offset=search_params['brightness_offset'])
                                            
        # 11. Apply noise to search image
        search_diff = min(1.0, args.difficulty * args.search_noise_multiplier)
        search_noisy = apply_noise(search_degraded, difficulty=search_diff, rng=rng)
        
        # 12. Compute ground truth center
        true_center_x = crop_center_x / NOMINAL_SCALE
        true_center_y = crop_center_y / NOMINAL_SCALE
        
        # 13. Save outputs
        ref_path = os.path.join(args.output, f"reference_{i:03d}.png")
        search_path = os.path.join(args.output, f"search_{i:03d}.png")
        meta_path = os.path.join(args.output, f"metadata_{i:03d}.json")
        
        save_image(ref_noisy, ref_path)
        save_image(search_noisy, search_path)
        
        metadata = {
            "index": i,
            "style": args.style,
            "true_center_x": float(true_center_x),
            "true_center_y": float(true_center_y),
            "reference_crop_x": int(crop_center_x),
            "reference_crop_y": int(crop_center_y),
            "pitch_x": float(pitch_x / NOMINAL_SCALE),
            "pitch_y": float(pitch_y / NOMINAL_SCALE),
            "rotation_ref": float(ref_params['rotation_deg']),
            "rotation_search": float(search_params['rotation_deg']),
            "scale_factor": float(search_params['scale_jitter']),
            "difficulty": float(args.difficulty),
            "noise_params": {
                "ref_blur": float(ref_params['blur_sigma']),
                "search_blur": float(search_params['blur_sigma'])
            }
        }
        save_metadata(metadata, meta_path)
        
    print("Dataset generation complete!")

if __name__ == "__main__":
    main()
