#!/usr/bin/env python3
"""
MODEL TRAINING LAB - Lord Protocol v2.0
Local LLM fine-tuning on Apple Silicon using MLX
"""
import asyncio, json, logging, subprocess, os, shutil, uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

ROOT = Path.home() / "STEM_SCAFFOLDING" / "MODEL_TRAINING_LAB"
DATA_DIR = ROOT / "datasets"
MODELS_DIR = ROOT / "models"
ADAPTERS_DIR = ROOT / "adapters"
EXPORTS_DIR = ROOT / "exports"
LOG_DIR = ROOT / "logs"

for d in [DATA_DIR, MODELS_DIR, ADAPTERS_DIR, EXPORTS_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "training.log"), logging.StreamHandler()])
logger = logging.getLogger("TrainingLab")

@dataclass
class TrainingConfig:
    base_model: str = "mlx-community/Llama-3.2-1B-Instruct-4bit"
    dataset_name: str = ""
    lora_layers: int = 16
    lora_rank: int = 8
    batch_size: int = 4
    learning_rate: float = 1e-5
    num_iterations: int = 500
    save_every: int = 100

@dataclass
class TrainingJob:
    job_id: str
    config: TrainingConfig
    status: str = "pending"
    started_at: str = ""
    current_iter: int = 0
    loss: float = 0.0

class DatasetManager:
    """Manage training datasets in JSONL format."""
    
    @staticmethod
    def create_from_conversations(name: str, conversations: List[Dict]) -> Path:
        """Create dataset from conversations. Each conv has 'messages' list."""
        dataset_dir = DATA_DIR / name
        dataset_dir.mkdir(exist_ok=True)
        
        # Split 80/10/10
        n = len(conversations)
        train_end = int(n * 0.8)
        valid_end = int(n * 0.9)
        
        splits = [
            ("train.jsonl", conversations[:train_end]),
            ("valid.jsonl", conversations[train_end:valid_end]),
            ("test.jsonl", conversations[valid_end:])
        ]
        
        for filename, data in splits:
            with open(dataset_dir / filename, 'w') as f:
                for conv in data:
                    f.write(json.dumps(conv) + '\n')
        
        logger.info(f"Created dataset '{name}' with {n} samples")
        return dataset_dir
    
    @staticmethod
    def create_from_qa_pairs(name: str, qa_pairs: List[tuple]) -> Path:
        """Create dataset from (question, answer) pairs."""
        conversations = []
        for q, a in qa_pairs:
            conversations.append({
                "messages": [
                    {"role": "user", "content": q},
                    {"role": "assistant", "content": a}
                ]
            })
        return DatasetManager.create_from_conversations(name, conversations)
    
    @staticmethod
    def list_datasets() -> List[str]:
        return [d.name for d in DATA_DIR.iterdir() if d.is_dir() and (d / "train.jsonl").exists()]

class MLXTrainer:
    """Fine-tune models using MLX-LM."""
    
    def __init__(self):
        self.jobs: Dict[str, TrainingJob] = {}
        self.current_process = None
    
    def check_mlx_installed(self) -> bool:
        try:
            subprocess.run(['python3', '-c', 'import mlx_lm'], capture_output=True, check=True)
            return True
        except:
            return False
    
    async def install_mlx(self):
        logger.info("Installing MLX-LM...")
        proc = await asyncio.create_subprocess_exec(
            'pip3', 'install', 'mlx-lm', 'huggingface_hub',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        await proc.communicate()
        logger.info("MLX-LM installed!")
    
    async def download_model(self, model_name: str) -> Path:
        """Download model from HuggingFace."""
        logger.info(f"Downloading model: {model_name}")
        model_dir = MODELS_DIR / model_name.replace("/", "_")
        
        if model_dir.exists():
            logger.info("Model already downloaded")
            return model_dir
        
        proc = await asyncio.create_subprocess_exec(
            'python3', '-m', 'mlx_lm.convert',
            '--hf-path', model_name,
            '--mlx-path', str(model_dir),
            '-q',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await proc.communicate()
        
        if proc.returncode == 0:
            logger.info(f"Model downloaded to {model_dir}")
        else:
            logger.error(f"Download failed: {stderr.decode()}")
        
        return model_dir
    
    async def train(self, config: TrainingConfig) -> TrainingJob:
        """Start LoRA fine-tuning."""
        job_id = str(uuid.uuid4())[:8]
        job = TrainingJob(
            job_id=job_id,
            config=config,
            status="running",
            started_at=datetime.now().isoformat()
        )
        self.jobs[job_id] = job
        
        dataset_path = DATA_DIR / config.dataset_name
        adapter_path = ADAPTERS_DIR / f"{config.dataset_name}_{job_id}"
        
        if not dataset_path.exists():
            job.status = "failed"
            logger.error(f"Dataset not found: {config.dataset_name}")
            return job
        
        logger.info(f"Starting training job {job_id}")
        logger.info(f"  Model: {config.base_model}")
        logger.info(f"  Dataset: {config.dataset_name}")
        logger.info(f"  Iterations: {config.num_iterations}")
        
        # Build command
        cmd = [
            'python3', '-m', 'mlx_lm.lora',
            '--model', config.base_model,
            '--train',
            '--data', str(dataset_path),
            '--adapter-path', str(adapter_path),
            '--batch-size', str(config.batch_size),
            '--lora-layers', str(config.lora_layers),
            '--iters', str(config.num_iterations),
            '--save-every', str(config.save_every),
            '--learning-rate', str(config.learning_rate),
        ]
        
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT)
            self.current_process = proc
            
            # Stream output
            while True:
                line = await proc.stdout.readline()
                if not line:
                    break
                text = line.decode().strip()
                logger.info(f"[Train] {text}")
                
                # Parse progress
                if "Iter" in text and "loss" in text:
                    try:
                        parts = text.split()
                        for i, p in enumerate(parts):
                            if p == "Iter":
                                job.current_iter = int(parts[i+1].rstrip(':'))
                            if p == "loss":
                                job.loss = float(parts[i+1])
                    except:
                        pass
            
            await proc.wait()
            
            if proc.returncode == 0:
                job.status = "completed"
                logger.info(f"Training completed! Adapters saved to {adapter_path}")
            else:
                job.status = "failed"
                
        except Exception as e:
            job.status = "failed"
            logger.error(f"Training failed: {e}")
        
        return job
    
    async def generate(self, model: str, adapter_path: Optional[str], prompt: str, max_tokens: int = 256) -> str:
        """Generate text using trained model."""
        cmd = ['python3', '-m', 'mlx_lm.generate', '--model', model, '--prompt', prompt, '--max-tokens', str(max_tokens)]
        
        if adapter_path:
            cmd.extend(['--adapter-path', adapter_path])
        
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, _ = await proc.communicate()
        return stdout.decode()
    
    async def fuse_adapters(self, base_model: str, adapter_path: str, output_path: str) -> bool:
        """Fuse LoRA adapters with base model."""
        logger.info(f"Fusing adapters from {adapter_path}")
        
        cmd = ['python3', '-m', 'mlx_lm.fuse', '--model', base_model, '--adapter-path', adapter_path, 
               '--save-path', output_path, '-dq']
        
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        await proc.communicate()
        
        return proc.returncode == 0
    
    def list_adapters(self) -> List[str]:
        return [d.name for d in ADAPTERS_DIR.iterdir() if d.is_dir()]

class OllamaExporter:
    """Export trained models to Ollama."""
    
    @staticmethod
    async def export_to_gguf(mlx_model_path: str, output_name: str) -> Optional[Path]:
        """Convert MLX model to GGUF for Ollama."""
        logger.info(f"Converting to GGUF: {output_name}")
        
        gguf_path = EXPORTS_DIR / f"{output_name}.gguf"
        
        # This requires llama.cpp's convert script
        # First check if llama.cpp is available
        llama_cpp = Path.home() / "llama.cpp"
        
        if not llama_cpp.exists():
            logger.warning("llama.cpp not found. Installing...")
            proc = await asyncio.create_subprocess_shell(
                f"git clone https://github.com/ggerganov/llama.cpp.git {llama_cpp}",
                stdout=asyncio.subprocess.PIPE)
            await proc.communicate()
        
        # Convert
        convert_script = llama_cpp / "convert_hf_to_gguf.py"
        if convert_script.exists():
            proc = await asyncio.create_subprocess_exec(
                'python3', str(convert_script), mlx_model_path, '--outfile', str(gguf_path),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            await proc.communicate()
            
            if gguf_path.exists():
                logger.info(f"GGUF exported: {gguf_path}")
                return gguf_path
        
        return None
    
    @staticmethod
    async def create_ollama_model(name: str, gguf_path: Path, system_prompt: str = "") -> bool:
        """Create Ollama model from GGUF."""
        modelfile_path = EXPORTS_DIR / f"{name}.Modelfile"
        
        modelfile_content = f'''FROM {gguf_path}
PARAMETER temperature 0.7
PARAMETER num_ctx 4096
SYSTEM "{system_prompt or 'You are a helpful AI assistant.'}"
'''
        modelfile_path.write_text(modelfile_content)
        
        proc = await asyncio.create_subprocess_exec(
            'ollama', 'create', name, '-f', str(modelfile_path),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await proc.communicate()
        
        if proc.returncode == 0:
            logger.info(f"Ollama model created: {name}")
            return True
        else:
            logger.error(f"Failed: {stderr.decode()}")
            return False

# =============================================================================
# CLI INTERFACE
# =============================================================================

async def interactive_menu():
    """Interactive training menu."""
    trainer = MLXTrainer()
    
    print("\n" + "="*60)
    print("🧪 MODEL TRAINING LAB - Lord Protocol v2.0")
    print("="*60)
    
    # Check MLX
    if not trainer.check_mlx_installed():
        print("\n⚠️  MLX-LM not installed. Installing...")
        await trainer.install_mlx()
    
    while True:
        print("\n📋 MENU")
        print("1. Create dataset from Q&A pairs")
        print("2. List datasets")
        print("3. Train model (LoRA)")
        print("4. Generate text")
        print("5. List trained adapters")
        print("6. Export to Ollama")
        print("0. Exit")
        
        choice = input("\nChoice: ").strip()
        
        if choice == "1":
            name = input("Dataset name: ").strip()
            print("Enter Q&A pairs (empty line to finish):")
            pairs = []
            while True:
                q = input("Q: ").strip()
                if not q: break
                a = input("A: ").strip()
                pairs.append((q, a))
            if pairs:
                DatasetManager.create_from_qa_pairs(name, pairs)
                print(f"✅ Dataset '{name}' created with {len(pairs)} pairs")
        
        elif choice == "2":
            datasets = DatasetManager.list_datasets()
            print(f"\n📁 Datasets: {datasets if datasets else 'None'}")
        
        elif choice == "3":
            datasets = DatasetManager.list_datasets()
            if not datasets:
                print("❌ No datasets. Create one first.")
                continue
            
            print(f"Available datasets: {datasets}")
            dataset = input("Dataset name: ").strip()
            model = input("Base model [mlx-community/Llama-3.2-1B-Instruct-4bit]: ").strip()
            iters = input("Iterations [500]: ").strip()
            
            config = TrainingConfig(
                base_model=model or "mlx-community/Llama-3.2-1B-Instruct-4bit",
                dataset_name=dataset,
                num_iterations=int(iters) if iters else 500
            )
            
            print("\n🚀 Starting training...")
            job = await trainer.train(config)
            print(f"\n✅ Job {job.job_id}: {job.status}")
        
        elif choice == "4":
            adapters = trainer.list_adapters()
            print(f"Adapters: {adapters}")
            adapter = input("Adapter path (or empty for base): ").strip()
            model = input("Model: ").strip() or "mlx-community/Llama-3.2-1B-Instruct-4bit"
            prompt = input("Prompt: ").strip()
            
            adapter_path = str(ADAPTERS_DIR / adapter) if adapter else None
            result = await trainer.generate(model, adapter_path, prompt)
            print(f"\n📝 Response:\n{result}")
        
        elif choice == "5":
            print(f"\n🔧 Adapters: {trainer.list_adapters()}")
        
        elif choice == "6":
            print("Export to Ollama (requires llama.cpp)")
            # This is a placeholder - full implementation needs more steps
            print("Coming soon...")
        
        elif choice == "0":
            break

if __name__ == "__main__":
    asyncio.run(interactive_menu())
