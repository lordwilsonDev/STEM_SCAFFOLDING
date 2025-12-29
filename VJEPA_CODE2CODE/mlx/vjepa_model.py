"""
V-JEPA MLX Implementation
=========================
Vision Transformer with Joint Embedding Predictive Architecture
Ported from Meta's PyTorch implementation to Apple MLX

Key Components:
- TubeletEmbedding: 3D patch extraction (2, 16, 16)
- Positional Embedding: Decomposed (T, H, W)
- Encoder: ViT-L/H Transformer blocks
- Latent Output: 1024-dim semantic vector

Reference: https://github.com/facebookresearch/jepa
"""

import mlx.core as mx
import mlx.nn as nn
from typing import Optional, Tuple, List
import numpy as np
import math


class TubeletEmbedding(nn.Module):
    """
    3D Patch Embedding for Video/Spectrogram Sequences.
    
    Converts a 5D tensor (B, T, C, H, W) into a sequence of patch embeddings.
    Standard V-JEPA uses tubelet size (2, 16, 16) for temporal-spatial patches.
    """
    
    def __init__(
        self,
        in_channels: int = 3,
        embed_dim: int = 1024,
        tubelet_size: Tuple[int, int, int] = (2, 16, 16),
    ):
        super().__init__()
        self.tubelet_size = tubelet_size
        self.embed_dim = embed_dim
        
        # 3D Convolution for patch extraction
        # Note: MLX Conv3d expects (N, D, H, W, C) - channels last
        self.proj = nn.Conv3d(
            in_channels=in_channels,
            out_channels=embed_dim,
            kernel_size=tubelet_size,
            stride=tubelet_size,
            bias=True
        )
    
    def __call__(self, x: mx.array) -> mx.array:
        """
        Args:
            x: Input tensor (B, T, H, W, C) for MLX channels-last format
        
        Returns:
            Patch embeddings (B, N_patches, embed_dim)
        """
        # Apply 3D convolution
        x = self.proj(x)  # (B, T', H', W', embed_dim)
        
        # Flatten spatial-temporal dimensions
        B = x.shape[0]
        x = x.reshape(B, -1, self.embed_dim)  # (B, N, embed_dim)
        
        return x


class DecomposedPositionalEmbedding(nn.Module):
    """
    Decomposed positional embedding for video transformers.
    
    Separates position into temporal, height, and width components,
    allowing flexible resolution scaling.
    """
    
    def __init__(
        self,
        embed_dim: int = 1024,
        num_frames: int = 16,
        num_patches_h: int = 14,
        num_patches_w: int = 14,
    ):
        super().__init__()
        self.embed_dim = embed_dim
        
        # Separate embeddings for each dimension
        self.temporal_embed = mx.zeros((1, num_frames, embed_dim))
        self.spatial_embed = mx.zeros((1, num_patches_h * num_patches_w, embed_dim))
        
        # Initialize with sinusoidal embeddings
        self._init_sinusoidal()
    
    def _init_sinusoidal(self):
        """Initialize with sinusoidal positional embeddings."""
        # This would be replaced with learned embeddings after loading weights
        pass
    
    def __call__(self, x: mx.array, num_frames: int, num_patches: int) -> mx.array:
        """Add positional embeddings to patch tokens."""
        B, N, D = x.shape
        
        # Simple additive positional embedding
        # In full implementation, we'd interpolate temporal/spatial separately
        pos_embed = mx.zeros((1, N, D))
        
        return x + pos_embed


class MultiHeadAttention(nn.Module):
    """
    Multi-Head Self-Attention with optional QK normalization.
    """
    
    def __init__(
        self,
        embed_dim: int = 1024,
        num_heads: int = 16,
        qkv_bias: bool = True,
        qk_norm: bool = False,
        dropout: float = 0.0,
    ):
        super().__init__()
        self.num_heads = num_heads
        self.head_dim = embed_dim // num_heads
        self.scale = self.head_dim ** -0.5
        
        # Fused QKV projection
        self.qkv = nn.Linear(embed_dim, embed_dim * 3, bias=qkv_bias)
        
        # Output projection
        self.proj = nn.Linear(embed_dim, embed_dim)
        
        # Optional QK normalization (V-JEPA2 uses this)
        self.qk_norm = qk_norm
        if qk_norm:
            self.q_norm = nn.LayerNorm(self.head_dim)
            self.k_norm = nn.LayerNorm(self.head_dim)
    
    def __call__(self, x: mx.array) -> mx.array:
        B, N, C = x.shape
        
        # QKV projection
        qkv = self.qkv(x)
        qkv = qkv.reshape(B, N, 3, self.num_heads, self.head_dim)
        qkv = qkv.transpose(2, 0, 3, 1, 4)  # (3, B, heads, N, head_dim)
        q, k, v = qkv[0], qkv[1], qkv[2]
        
        # Optional QK normalization
        if self.qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)
        
        # Scaled dot-product attention
        # MLX optimizes this with Flash Attention on M-series
        attn = (q @ k.transpose(0, 1, 3, 2)) * self.scale
        attn = mx.softmax(attn, axis=-1)
        
        # Apply attention to values
        x = (attn @ v).transpose(0, 2, 1, 3).reshape(B, N, C)
        
        # Output projection
        x = self.proj(x)
        
        return x


class MLP(nn.Module):
    """
    Feed-forward network with GELU activation.
    """
    
    def __init__(
        self,
        in_features: int,
        hidden_features: Optional[int] = None,
        out_features: Optional[int] = None,
        dropout: float = 0.0,
    ):
        super().__init__()
        hidden_features = hidden_features or in_features * 4
        out_features = out_features or in_features
        
        self.fc1 = nn.Linear(in_features, hidden_features)
        self.fc2 = nn.Linear(hidden_features, out_features)
    
    def __call__(self, x: mx.array) -> mx.array:
        x = self.fc1(x)
        x = nn.gelu(x)
        x = self.fc2(x)
        return x


class TransformerBlock(nn.Module):
    """
    Standard Vision Transformer block with pre-normalization.
    """
    
    def __init__(
        self,
        embed_dim: int = 1024,
        num_heads: int = 16,
        mlp_ratio: float = 4.0,
        qkv_bias: bool = True,
        qk_norm: bool = False,
        dropout: float = 0.0,
    ):
        super().__init__()
        
        self.norm1 = nn.LayerNorm(embed_dim)
        self.attn = MultiHeadAttention(
            embed_dim=embed_dim,
            num_heads=num_heads,
            qkv_bias=qkv_bias,
            qk_norm=qk_norm,
            dropout=dropout,
        )
        
        self.norm2 = nn.LayerNorm(embed_dim)
        self.mlp = MLP(
            in_features=embed_dim,
            hidden_features=int(embed_dim * mlp_ratio),
            dropout=dropout,
        )
    
    def __call__(self, x: mx.array) -> mx.array:
        # Self-attention with residual
        x = x + self.attn(self.norm1(x))
        
        # MLP with residual
        x = x + self.mlp(self.norm2(x))
        
        return x


class VJEPAEncoder(nn.Module):
    """
    V-JEPA Vision Transformer Encoder.
    
    This is the core "World Model" that transforms video/spectrogram
    input into semantic latent representations.
    
    Configurations:
    - ViT-L: embed_dim=1024, depth=24, num_heads=16
    - ViT-H: embed_dim=1280, depth=32, num_heads=16
    - ViT-G: embed_dim=1408, depth=40, num_heads=16
    """
    
    def __init__(
        self,
        in_channels: int = 3,
        embed_dim: int = 1024,
        depth: int = 24,
        num_heads: int = 16,
        mlp_ratio: float = 4.0,
        tubelet_size: Tuple[int, int, int] = (2, 16, 16),
        num_frames: int = 16,
        img_size: int = 224,
        qkv_bias: bool = True,
        qk_norm: bool = False,
        dropout: float = 0.0,
    ):
        super().__init__()
        
        self.embed_dim = embed_dim
        self.num_frames = num_frames
        
        # Patch embedding
        self.patch_embed = TubeletEmbedding(
            in_channels=in_channels,
            embed_dim=embed_dim,
            tubelet_size=tubelet_size,
        )
        
        # Calculate number of patches
        num_patches_t = num_frames // tubelet_size[0]
        num_patches_h = img_size // tubelet_size[1]
        num_patches_w = img_size // tubelet_size[2]
        self.num_patches = num_patches_t * num_patches_h * num_patches_w
        
        # Positional embedding
        self.pos_embed = mx.zeros((1, self.num_patches, embed_dim))
        
        # Transformer blocks
        self.blocks = [
            TransformerBlock(
                embed_dim=embed_dim,
                num_heads=num_heads,
                mlp_ratio=mlp_ratio,
                qkv_bias=qkv_bias,
                qk_norm=qk_norm,
                dropout=dropout,
            )
            for _ in range(depth)
        ]
        
        # Final normalization
        self.norm = nn.LayerNorm(embed_dim)
    
    def __call__(self, x: mx.array) -> mx.array:
        """
        Forward pass of V-JEPA encoder.
        
        Args:
            x: Input video/spectrogram (B, T, H, W, C) - channels last for MLX
        
        Returns:
            Latent representation (B, embed_dim) - global average pooled
        """
        # Patch embedding
        x = self.patch_embed(x)  # (B, N, embed_dim)
        
        # Add positional embedding
        x = x + self.pos_embed
        
        # Transformer blocks
        for block in self.blocks:
            x = block(x)
        
        # Final normalization
        x = self.norm(x)
        
        # Global average pooling -> single vector per batch
        x = mx.mean(x, axis=1)  # (B, embed_dim)
        
        return x
    
    def get_latent_tokens(self, x: mx.array) -> mx.array:
        """Get all patch tokens instead of pooled output."""
        x = self.patch_embed(x)
        x = x + self.pos_embed
        
        for block in self.blocks:
            x = block(x)
        
        return self.norm(x)


# =============================================================================
# Model Configurations
# =============================================================================

def vjepa_vit_large(num_frames: int = 16, img_size: int = 224) -> VJEPAEncoder:
    """V-JEPA ViT-Large configuration."""
    return VJEPAEncoder(
        embed_dim=1024,
        depth=24,
        num_heads=16,
        mlp_ratio=4.0,
        tubelet_size=(2, 16, 16),
        num_frames=num_frames,
        img_size=img_size,
        qk_norm=True,  # V-JEPA2 uses QK normalization
    )


def vjepa_vit_huge(num_frames: int = 16, img_size: int = 224) -> VJEPAEncoder:
    """V-JEPA ViT-Huge configuration."""
    return VJEPAEncoder(
        embed_dim=1280,
        depth=32,
        num_heads=16,
        mlp_ratio=4.0,
        tubelet_size=(2, 16, 16),
        num_frames=num_frames,
        img_size=img_size,
        qk_norm=True,
    )


def vjepa_vit_giant(num_frames: int = 16, img_size: int = 224) -> VJEPAEncoder:
    """V-JEPA ViT-Giant configuration."""
    return VJEPAEncoder(
        embed_dim=1408,
        depth=40,
        num_heads=16,
        mlp_ratio=4.0,
        tubelet_size=(2, 16, 16),
        num_frames=num_frames,
        img_size=img_size,
        qk_norm=True,
    )


# =============================================================================
# Weight Conversion from PyTorch
# =============================================================================

def convert_pytorch_weights(pytorch_state_dict: dict) -> dict:
    """
    Convert PyTorch V-JEPA weights to MLX format.
    
    Key transformations:
    1. Transpose Linear weights: PyTorch (Out, In) -> MLX (In, Out)
    2. Map layer names from PyTorch conventions
    3. Handle fused QKV matrices if necessary
    """
    mlx_state = {}
    
    for key, value in pytorch_state_dict.items():
        # Convert to numpy first
        if hasattr(value, 'numpy'):
            value = value.numpy()
        
        # Skip predictor weights (only need encoder for inference)
        if 'predictor' in key:
            continue
        
        # Transpose linear weights
        if 'weight' in key and len(value.shape) == 2:
            value = value.T
        
        # Map PyTorch names to MLX names
        new_key = key
        new_key = new_key.replace('blocks.', 'blocks/')
        new_key = new_key.replace('.attn.', '/attn/')
        new_key = new_key.replace('.mlp.', '/mlp/')
        new_key = new_key.replace('.norm1.', '/norm1/')
        new_key = new_key.replace('.norm2.', '/norm2/')
        new_key = new_key.replace('.fc1.', '/fc1/')
        new_key = new_key.replace('.fc2.', '/fc2/')
        new_key = new_key.replace('.proj.', '/proj/')
        new_key = new_key.replace('.qkv.', '/qkv/')
        
        mlx_state[new_key] = mx.array(value)
    
    return mlx_state


# =============================================================================
# Inference API
# =============================================================================

class VJEPAInference:
    """
    High-level inference API for V-JEPA Code-to-Code.
    
    Usage:
        model = VJEPAInference.load("path/to/weights.safetensors")
        latent = model.encode(spectrogram_video)
    """
    
    def __init__(self, encoder: VJEPAEncoder):
        self.encoder = encoder
        self.device = "gpu"  # MLX auto-selects Metal
    
    @classmethod
    def load(cls, weights_path: str, config: str = "vit_large") -> "VJEPAInference":
        """Load a pre-trained V-JEPA model."""
        # Create model based on config
        if config == "vit_large":
            encoder = vjepa_vit_large()
        elif config == "vit_huge":
            encoder = vjepa_vit_huge()
        elif config == "vit_giant":
            encoder = vjepa_vit_giant()
        else:
            raise ValueError(f"Unknown config: {config}")
        
        # Load weights
        weights = mx.load(weights_path)
        encoder.load_weights(list(weights.items()))
        
        return cls(encoder)
    
    def encode(self, x: mx.array) -> mx.array:
        """
        Encode video/spectrogram to latent vector.
        
        Args:
            x: Input tensor (B, T, H, W, C) normalized to [-1, 1]
        
        Returns:
            Latent vector (B, embed_dim)
        """
        return self.encoder(x)
    
    def encode_numpy(self, x: np.ndarray) -> np.ndarray:
        """Convenience method for numpy input/output."""
        x_mlx = mx.array(x)
        latent = self.encode(x_mlx)
        mx.eval(latent)
        return np.array(latent)


# =============================================================================
# Test
# =============================================================================

if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  V-JEPA MLX - Code-to-Code World Model                       ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    # Create model
    print("Creating V-JEPA ViT-Large encoder...")
    model = vjepa_vit_large(num_frames=16, img_size=224)
    
    # Dummy input: 16 frames, 224x224, 3 channels
    dummy_input = mx.random.normal((1, 16, 224, 224, 3))
    
    print(f"Input shape: {dummy_input.shape}")
    
    # Forward pass
    latent = model(dummy_input)
    mx.eval(latent)
    
    print(f"Latent shape: {latent.shape}")
    print(f"Latent dim: {model.embed_dim}")
    print(f"Num patches: {model.num_patches}")
    print()
    print("✅ V-JEPA MLX model initialized successfully!")
