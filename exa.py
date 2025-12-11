import itertools
import json
import os
from datetime import datetime
from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesis

class PortConfigurationExplorer:
    def __init__(self, solver="kissat", kissat_dir="/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"):
        self.solver = solver
        self.kissat_dir = kissat_dir
        self.results = []
        
    def generate_port_configurations(self, max_i, max_j, max_k, num_ports, fixed_stabilizers):
        """
        Generate all possible port configurations for given volume constraints
        
        Args:
            max_i, max_j, max_k: Volume dimensions
            num_ports: Number of ports needed
            fixed_stabilizers: List of stabilizers (determines port roles)
            
        Returns:
            List of port configuration dictionaries
        """
        configurations = []
        
        # Define possible directions and basis directions
        directions = ['+I', '-I', '+J', '-J', '+K', '-K']
        basis_directions = ['I', 'J', 'K']
        
        # Generate all possible locations within the volume
        all_locations = []
        for i in range(max_i + 1):
            for j in range(max_j + 1):
                for k in range(max_k + 1):
                    # Only consider boundary locations for ports
                    if (i == 0 or i == max_i or j == 0 or j == max_j or k == 0 or k == max_k):
                        all_locations.append([i, j, k])
        
        # Generate all combinations of port locations
        for loc_combination in itertools.combinations(all_locations, num_ports):
            # For each permutation of the ports (different assignments of ports to stabilizer positions)
            for port_permutation in itertools.permutations(range(num_ports)):
                # Generate direction combinations
                for dir_combination in itertools.product(directions, repeat=num_ports):
                    # Generate basis direction combinations
                    for basis_combination in itertools.product(basis_directions, repeat=num_ports):
                        
                        # Check if configuration is valid (ports must point into volume)
                        valid = True
                        ports = []
                        for idx, port_idx in enumerate(port_permutation):
                            loc = loc_combination[port_idx]
                            direction = dir_combination[idx]
                            basis = basis_combination[idx]
                            
                            # Validate direction points into volume
                            if not self._is_direction_valid(loc, direction, max_i, max_j, max_k):
                                valid = False
                                break
                            
                            ports.append({
                                "location": loc,
                                "direction": direction,
                                "z_basis_direction": basis
                            })
                        
                        if valid:
                            configurations.append({
                                "max_i": max_i,
                                "max_j": max_j,
                                "max_k": max_k,
                                "ports": ports,
                                "stabilizers": fixed_stabilizers
                            })
        
        return configurations
    
    def _is_direction_valid(self, location, direction, max_i, max_j, max_k):
        """Check if direction points from boundary into the volume"""
        i, j, k = location
        
        # Check if on boundary
        on_boundary = (i == 0 or i == max_i or j == 0 or j == max_j or k == 0 or k == max_k)
        if not on_boundary:
            return False
        
        # Check direction points inward
        if direction == '+I' and i == max_i:
            return False
        elif direction == '-I' and i == 0:
            return False
        elif direction == '+J' and j == max_j:
            return False
        elif direction == '-J' and j == 0:
            return False
        elif direction == '+K' and k == max_k:
            return False
        elif direction == '-K' and k == 0:
            return False
            
        return True
    
    def smart_exploration(self, base_config, symmetry_aware=True):
        """
        Smart exploration focusing on likely good configurations
        
        Args:
            base_config: Base configuration dictionary
            symmetry_aware: Whether to exploit symmetries in the problem
        """
        max_i = base_config["max_i"]
        max_j = base_config["max_j"]
        max_k = base_config["max_k"]
        num_ports = len(base_config["ports"])
        stabilizers = base_config["stabilizers"]
        
        smart_configs = []
        
        # Strategy 1: Try configurations similar to known good ones
        # Based on paper examples, CNOT typically has inputs at bottom, outputs at top
        if "CNOT" in str(stabilizers) or len(stabilizers) == 4:  # Heuristic for CNOT
            # Try different arrangements with inputs at k=0, outputs at k=max_k
            input_locations = [[1, 0, 0], [0, 1, 0], [0, 0, 0], [1, 1, 0]]
            output_locations = [[1, 0, max_k], [0, 1, max_k], [0, 0, max_k], [1, 1, max_k]]
            
            for in1, in2 in itertools.combinations(input_locations, 2):
                for out1, out2 in itertools.combinations(output_locations, 2):
                    for in_perm in itertools.permutations([in1, in2]):
                        for out_perm in itertools.permutations([out1, out2]):
                            ports = [
                                {"location": in_perm[0], "direction": "+K", "z_basis_direction": "J"},
                                {"location": in_perm[1], "direction": "+K", "z_basis_direction": "J"},
                                {"location": out_perm[0], "direction": "-K", "z_basis_direction": "J"},
                                {"location": out_perm[1], "direction": "-K", "z_basis_direction": "J"}
                            ]
                            
                            smart_configs.append({
                                "max_i": max_i,
                                "max_j": max_j,
                                "max_k": max_k,
                                "ports": ports,
                                "stabilizers": stabilizers
                            })
        
        return smart_configs
    
    def evaluate_configuration(self, config, timeout=30):
        """Evaluate a single port configuration"""
        try:
            start_time = datetime.now()
            
            las_synth = LatticeSurgerySynthesizer(solver=self.solver, kissat_dir=self.kissat_dir)
            result = las_synth.solve(specification=config)
            
            solve_time = (datetime.now() - start_time).total_seconds()
            
            if result.is_satisfiable():
                # Get optimized result
                optimized = result.after_default_optimizations()
                
                # Extract metrics
                metrics = {
                    "satisfiable": True,
                    "solve_time": solve_time,
                    "volume": config["max_i"] * config["max_j"] * config["max_k"],
                    "ports": config["ports"],
                    "stabilizers": config["stabilizers"]
                }
                
                # Save successful configuration
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = f"exploration_results/{timestamp}"
                os.makedirs(output_dir, exist_ok=True)
                
                optimized.save_lasre(f"{output_dir}/config.lasre.json")
                optimized.to_3d_model_gltf(f"{output_dir}/config.gltf", attach_axes=True)
                
                # Verify stabilizers
                try:
                    verification = optimized.verify_stabilizers_stimzx(
                        specification=config, 
                        print_stabilizers=False
                    )
                    metrics["verified"] = verification
                except:
                    metrics["verified"] = False
                
                return metrics
            else:
                return {
                    "satisfiable": False,
                    "solve_time": solve_time,
                    "ports": config["ports"],
                    "stabilizers": config["stabilizers"]
                }
                
        except Exception as e:
            return {
                "satisfiable": False,
                "error": str(e),
                "solve_time": timeout,
                "ports": config["ports"],
                "stabilizers": config["stabilizers"]
            }
    
    def explore(self, base_config, exploration_type="smart", max_configs=100):
        """
        Main exploration function
        
        Args:
            base_config: Base configuration dictionary
            exploration_type: "exhaustive", "smart", or "random"
            max_configs: Maximum number of configurations to test
        """
        print(f"Starting {exploration_type} exploration...")
        
        if exploration_type == "exhaustive":
            # Warning: This can generate HUGE number of configurations
            print("Warning: Exhaustive search may generate millions of configurations!")
            all_configs = self.generate_port_configurations(
                base_config["max_i"],
                base_config["max_j"],
                base_config["max_k"],
                len(base_config["ports"]),
                base_config["stabilizers"]
            )
            configs_to_test = all_configs[:max_configs]
            
        elif exploration_type == "smart":
            configs_to_test = self.smart_exploration(base_config)
            configs_to_test = configs_to_test[:max_configs]
            
        elif exploration_type == "random":
            # Random sampling from exhaustive generation
            all_configs = self.generate_port_configurations(
                base_config["max_i"],
                base_config["max_j"],
                base_config["max_k"],
                len(base_config["ports"]),
                base_config["stabilizers"]
            )
            import random
            random.shuffle(all_configs)
            configs_to_test = all_configs[:max_configs]
        
        print(f"Testing {len(configs_to_test)} configurations...")
        
        # Test each configuration
        for i, config in enumerate(configs_to_test):
            print(f"\nTesting configuration {i+1}/{len(configs_to_test)}")
            print(f"Ports: {config['ports']}")
            
            result = self.evaluate_configuration(config)
            self.results.append(result)
            
            print(f"Result: {'SAT' if result['satisfiable'] else 'UNSAT'}")
            if result['satisfiable']:
                print(f"Solve time: {result['solve_time']:.2f}s")
                if 'verified' in result:
                    print(f"Verified: {result['verified']}")
        
        # Analyze results
        self.analyze_results()
        
        return self.results
    
    def analyze_results(self):
        """Analyze and summarize exploration results"""
        if not self.results:
            print("No results to analyze")
            return
        
        sat_results = [r for r in self.results if r.get('satisfiable', False)]
        unsat_results = [r for r in self.results if not r.get('satisfiable', True)]
        
        print(f"\n{'='*50}")
        print("EXPLORATION SUMMARY")
        print(f"{'='*50}")
        print(f"Total configurations tested: {len(self.results)}")
        print(f"Satisfiable: {len(sat_results)}")
        print(f"Unsatisfiable: {len(unsat_results)}")
        
        if sat_results:
            avg_solve_time = sum(r.get('solve_time', 0) for r in sat_results) / len(sat_results)
            min_solve_time = min(r.get('solve_time', float('inf')) for r in sat_results)
            max_solve_time = max(r.get('solve_time', 0) for r in sat_results)
            
            print(f"\nSAT configurations analysis:")
            print(f"Average solve time: {avg_solve_time:.2f}s")
            print(f"Minimum solve time: {min_solve_time:.2f}s")
            print(f"Maximum solve time: {max_solve_time:.2f}s")
            
            # Find best configuration (fastest solve time)
            best_config = min(sat_results, key=lambda x: x.get('solve_time', float('inf')))
            print(f"\nBest configuration (fastest solve):")
            print(f"Solve time: {best_config['solve_time']:.2f}s")
            print(f"Ports: {best_config['ports']}")
        
        # Save results to file
        self.save_results()
    
    def save_results(self, filename="exploration_results.json"):
        """Save exploration results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"\nResults saved to {filename}")


# Usage example
if __name__ == "__main__":
    # Base configuration (similar to your input_dict0)
    base_config = {
        "max_i": 2,
        "max_j": 2,
        "max_k": 3,
        "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
        # Ports will be generated by the explorer
    }
    
    # Create explorer
    explorer = PortConfigurationExplorer(
        solver="kissat",
        kissat_dir="/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"
    )
    
    # Run smart exploration (recommended for CNOT)
    results = explorer.explore(
        base_config=base_config,
        exploration_type="smart",  # Options: "smart", "exhaustive", "random"
        max_configs=50  # Limit number of configurations to test
    )
    
    # You can also test specific configurations
    print("\nTesting specific configurations from your code...")
    
    # Test your original configurations
    test_configs = [
        {
            "max_i": 2, "max_j": 2, "max_k": 3,
            "ports": [
                {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
                {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
                {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
                {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
            ],
            "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
        },
        {
            "max_i": 2, "max_j": 2, "max_k": 3,
            "ports": [
                {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
                {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
                {"location": [0, 0, 3], "direction": "-K", "z_basis_direction": "J"},
                {"location": [1, 1, 3], "direction": "-K", "z_basis_direction": "J"},
            ],
            "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
        }
    ]
    
    for config in test_configs:
        print(f"\nTesting configuration: {config['ports']}")
        result = explorer.evaluate_configuration(config)
        print(f"Result: {'SAT' if result['satisfiable'] else 'UNSAT'}")
        if result['satisfiable']:
            print(f"Solve time: {result['solve_time']:.2f}s")