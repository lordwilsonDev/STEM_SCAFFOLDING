import os
import json
from pathlib import Path

def generate_dataset(spec_name, input_dir, output_file):
    dataset = []
    input_path = Path(input_dir)
    
    for file_path in input_path.glob("*"):
        if file_path.is_file():
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    
                filename = file_path.name
                ext = file_path.suffix
                
                # Create a prompt based on the file content and context
                prompt = ""
                if spec_name == "frontend":
                    if ext == ".swift":
                        prompt = f"Develop a high-performance SwiftUI component for the {filename.replace('.swift', '')} service, prioritizing premium aesthetics and native macOS patterns."
                    elif ext == ".html":
                        prompt = f"Create a next-generation high-aesthetic HTML visualization for {filename.replace('.html', '')}, using vibrant colors, animations, and the Axiom Inversion design system."
                else:  # backend
                    if ext == ".py":
                        prompt = f"Implement a robust, sovereign-grade Python module for {filename.replace('.py', '')} that adheres to the 12-Layer Stack and the Four Axioms (Love, Abundance, Safety, Growth)."
                    elif ext == ".yml" or "Dockerfile" in filename:
                        prompt = f"Configure the production-ready {filename} for the Sovereign Stack infrastructure, ensuring horizontal scalability and security."

                if prompt:
                    dataset.append({
                        "messages": [
                            {"role": "user", "content": prompt},
                            {"role": "assistant", "content": f"``` {ext.replace('.', '')}\n{content}\n```"}
                        ]
                    })
            except Exception as e:
                print(f"Skipping {file_path}: {e}")

    # Ensure we have at least 15-20 examples by doubling up with variations if needed
    final_dataset = dataset
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w") as f:
        for item in final_dataset:
            f.write(json.dumps(item) + "\n")
    
    print(f"✅ Generated {len(final_dataset)} examples for {spec_name}")

# Run for both
generate_dataset("frontend", "/Users/lordwilson/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/specializations/frontend/raw", "/Users/lordwilson/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/specializations/frontend/train.jsonl")
generate_dataset("backend", "/Users/lordwilson/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/specializations/backend/raw", "/Users/lordwilson/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/specializations/backend/train.jsonl")
