#!/usr/bin/env python3
"""
EXAMPLE: Create a Sovereign AI Training Dataset
"""
import json
from pathlib import Path

DATA_DIR = Path.home() / "STEM_SCAFFOLDING" / "MODEL_TRAINING_LAB" / "datasets" / "sovereign_ai"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Example training data for a Sovereign AI assistant
TRAINING_DATA = [
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant that runs locally."},
            {"role": "user", "content": "What is Sovereign AI?"},
            {"role": "assistant", "content": "Sovereign AI is a local-first artificial intelligence system that runs entirely on your own hardware, ensuring complete privacy, control, and independence from cloud services. It combines multiple layers including perception, reasoning, memory, and communication."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "How does the circuit breaker work?"},
            {"role": "assistant", "content": "The circuit breaker monitors system resources like memory and thermal state. When memory exceeds 85% or thermals become critical, it automatically hibernates heavy processes like MLX models to protect system stability. It uses three states: nominal, warning, and tripped."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "What is the MoIE Fortress?"},
            {"role": "assistant", "content": "MoIE Fortress (Mixture of Infinite Experts) is the core architecture of the Sovereign Stack. It provides energy management, model orchestration, and system protection. Components include the circuit breaker, model sentinel, concurrency guard, and governance logic."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "What models can I use locally?"},
            {"role": "assistant", "content": "You can use various models through Ollama including Llama 3, Phi-3, Mistral, and custom fine-tuned models. With MLX on Apple Silicon, you can run models up to 8B parameters comfortably on 16GB RAM using 4-bit quantization."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "How do I fine-tune a model?"},
            {"role": "assistant", "content": "Fine-tuning with MLX uses LoRA (Low-Rank Adaptation). Prepare your data in JSONL format, choose a base model, and run mlx_lm.lora with your training parameters. Typically 500-1000 iterations is enough for domain adaptation."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "What is the Guardian service?"},
            {"role": "assistant", "content": "The Guardian is the protective layer of the Sovereign Stack. It monitors all AI operations, enforces constitutional constraints, manages VJEPA perception, and coordinates with other system components through Redis and the circuit breaker."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "How does the immune system work?"},
            {"role": "assistant", "content": "The Self-Healing Immune System (SHIS) monitors processes for health issues, detects zombies and runaways, and automatically recovers crashed services. It learns from failures through error-inversion, turning past problems into prevention rules."}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a Sovereign AI assistant."},
            {"role": "user", "content": "What is model hot-swapping?"},
            {"role": "assistant", "content": "Model hot-swapping dynamically loads and unloads Ollama models based on memory pressure. When memory is low, it switches to lightweight models; when memory is plentiful, it can load more powerful models for better quality responses."}
        ]
    },
]

# Write splits
train_data = TRAINING_DATA[:6]
valid_data = TRAINING_DATA[6:7]
test_data = TRAINING_DATA[7:]

for filename, data in [("train.jsonl", train_data), ("valid.jsonl", valid_data), ("test.jsonl", test_data)]:
    with open(DATA_DIR / filename, 'w') as f:
        for entry in data:
            f.write(json.dumps(entry) + '\n')

print(f"✅ Created example dataset at {DATA_DIR}")
print(f"   Train: {len(train_data)} samples")
print(f"   Valid: {len(valid_data)} samples")
print(f"   Test: {len(test_data)} samples")
print()
print("To train:")
print(f"python3 -m mlx_lm.lora --model mlx-community/Llama-3.2-1B-Instruct-4bit --train --data {DATA_DIR} --iters 300")
