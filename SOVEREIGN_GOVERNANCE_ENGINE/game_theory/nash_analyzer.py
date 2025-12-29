#!/usr/bin/env python3
"""
Nash Equilibrium Analyzer - Game Theory Sidecar for SGE

Receives payoff matrices from Rust via Unix socket,
computes Nash equilibria using Nashpy,
returns stability analysis.

Integration: LORD PROTOCOL v3.0 - Game Theory Component
"""

import json
import socket
import logging
from pathlib import Path
from typing import Dict, List, Any, Tuple
import numpy as np

try:
    import nashpy as nash
except ImportError:
    print("ERROR: nashpy not installed!")
    print("Run: pip install nashpy")
    exit(1)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NashAnalyzer")


class NashEquilibriumAnalyzer:
    """
    Game theory sidecar for SGE.
    
    Listens on Unix socket for payoff matrices,
    computes Nash equilibria,
    returns stability scores.
    """
    
    def __init__(self, socket_path: str = "/tmp/sge_nash.sock"):
        self.socket_path = Path(socket_path)
        self.server_socket = None
        
        # Remove existing socket if present
        if self.socket_path.exists():
            self.socket_path.unlink()
        
    def start_server(self):
        """Start Unix socket server"""
        logger.info(f"🎮 Nash Analyzer starting on {self.socket_path}")
        
        self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_socket.bind(str(self.socket_path))
        self.server_socket.listen(5)
        
        logger.info("✅ Server ready for game theory analysis")
        
        while True:
            try:
                conn, _ = self.server_socket.accept()
                self._handle_request(conn)
            except Exception as e:
                logger.error(f"Server error: {e}")
    
    def _handle_request(self, conn: socket.socket):
        """Handle single analysis request from Rust"""
        try:
            # Receive data
            data = conn.recv(4096).decode('utf-8')
            request = json.loads(data)
            
            logger.info(f"📊 Analyzing proposal: {request.get('proposal_id')}")
            
            # Extract payoff matrix
            matrix = request['payoff_matrix']
            
            # Perform analysis
            result = self.analyze_game(matrix)
            
            # Send response
            response = json.dumps(result)
            conn.send(response.encode('utf-8'))
            
        except Exception as e:
            logger.error(f"Request handling error: {e}")
            error_response = json.dumps({"error": str(e)})
            conn.send(error_response.encode('utf-8'))
        
        finally:
            conn.close()
    
    def analyze_game(self, matrix_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute Nash equilibria for the given game.
        
        Args:
            matrix_data: Dict with 'player1_payoffs' and 'player2_payoffs'
        
        Returns:
            Dict with equilibria and stability score
        """
        # Parse payoff matrices
        p1_payoffs = np.array(matrix_data['player1_payoffs'])
        p2_payoffs = np.array(matrix_data['player2_payoffs'])
        
        logger.info(f"   Player 1 matrix shape: {p1_payoffs.shape}")
        logger.info(f"   Player 2 matrix shape: {p2_payoffs.shape}")
        
        # Create game
        game = nash.Game(p1_payoffs, p2_payoffs)
        
        # Compute equilibria using support enumeration
        equilibria = list(game.support_enumeration())
        
        logger.info(f"   Found {len(equilibria)} Nash equilibria")
        
        # Compute stability score
        stability_score = self._compute_stability(game, equilibria)
        
        # Format results
        result = {
            "equilibria_count": len(equilibria),
            "equilibria": [
                {
                    "player1_strategy": eq[0].tolist(),
                    "player2_strategy": eq[1].tolist()
                }
                for eq in equilibria[:5]  # Limit to first 5
            ],
            "stability_score": stability_score,
            "stable": stability_score > 0.7,
            "warning": self._generate_warning(stability_score, equilibria)
        }
        
        return result
    
    def _compute_stability(
        self,
        game: nash.Game,
        equilibria: List[Tuple[np.ndarray, np.ndarray]]
    ) -> float:
        """
        Compute stability score (0.0 to 1.0).
        
        Higher score = More stable equilibrium
        
        Factors:
        - Number of equilibria (fewer is more stable)
        - Variance in payoffs (lower is more stable)
        - Mixed vs pure strategies (pure is more stable)
        """
        if not equilibria:
            return 0.0
        
        # Factor 1: Fewer equilibria is more stable
        eq_count_score = 1.0 / (1.0 + len(equilibria) * 0.1)
        
        # Factor 2: Check if pure strategy exists
        pure_exists = any(
            self._is_pure_strategy(eq[0]) and self._is_pure_strategy(eq[1])
            for eq in equilibria
        )
        pure_score = 1.0 if pure_exists else 0.5
        
        # Factor 3: Variance in equilibria (lower is better)
        if len(equilibria) > 1:
            strategies = np.array([eq[0] for eq in equilibria])
            variance = np.var(strategies)
            variance_score = 1.0 / (1.0 + variance)
        else:
            variance_score = 1.0
        
        # Weighted combination
        stability = (
            eq_count_score * 0.3 +
            pure_score * 0.4 +
            variance_score * 0.3
        )
        
        return round(stability, 3)
    
    def _is_pure_strategy(self, strategy: np.ndarray) -> bool:
        """Check if strategy is pure (one action has probability 1)"""
        return np.any(strategy == 1.0)
    
    def _generate_warning(
        self,
        stability_score: float,
        equilibria: List[Tuple[np.ndarray, np.ndarray]]
    ) -> str:
        """Generate human-readable warning about instability"""
        if stability_score > 0.8:
            return None
        
        if stability_score < 0.3:
            return "⚠️ CRITICAL: High defection risk - proposal extremely unstable"
        
        if stability_score < 0.5:
            return "⚠️ WARNING: Moderate instability detected - expect strategic defection"
        
        if len(equilibria) > 5:
            return "⚠️ NOTICE: Multiple equilibria - outcome unpredictable"
        
        return "⚠️ NOTICE: Mixed strategies detected - coordination may be difficult"
    
    def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Nash Analyzer...")
        
        if self.server_socket:
            self.server_socket.close()
        
        if self.socket_path.exists():
            self.socket_path.unlink()


def main():
    """Entry point"""
    analyzer = NashEquilibriumAnalyzer()
    
    try:
        analyzer.start_server()
    except KeyboardInterrupt:
        logger.info("\nInterrupt received")
        analyzer.shutdown()


if __name__ == "__main__":
    main()
