import itertools
import json
import time
from typing import List, Dict, Any, Optional
from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesizer

class PortConfigurationExplorer:
    """Efficient explorer for port configurations using existing synthesizer"""
    
    def __init__(self, las_synth: LatticeSurgerySynthesizer):
        self.las_synth = las_synth
        self.results = []
    
    def generate_port_candidates(self, max_i: int, max_j: int, max_k: int, 
                                num_ports: int, constraints: Optional[Dict] = None) -> List[List[Dict]]:
        """
        Generate candidate port configurations based on constraints
        
        Args:
            max_i, max_j, max_k: Volume dimensions
            num_ports: Number of ports needed
            constraints: Optional constraints on port placement
        
        Returns:
            List of port configuration candidates
        """
        candidates = []
        
        # Default constraints for CNOT-like operations
        if constraints is None:
            constraints = {
                'input_face': 'bottom',  # Inputs on bottom face (k=0)
                'output_face': 'top',    # Outputs on top face (k=max_k)
                'direction': 'K',        # Vertical connections
                'basis': 'J'             # Z-basis direction
            }
        
        # Generate port positions based on constraints
        if constraints.get('input_face') == 'bottom':
            input_positions = []
            for i in range(max_i + 1):
                for j in range(max_j + 1):
                    input_positions.append({
                        'location': [i, j, 0],
                        'direction': '+K',
                        'z_basis_direction': constraints.get('basis', 'J')
                    })
        
        if constraints.get('output_face') == 'top':
            output_positions = []
            for i in range(max_i + 1):
                for j in range(max_j + 1):
                    output_positions.append({
                        'location': [i, j, max_k],
                        'direction': '-K',
                        'z_basis_direction': constraints.get('basis', 'J')
                    })
        
        # Generate all combinations of input/output positions
        # Assuming half are inputs, half are outputs
        num_inputs = num_ports // 2
        num_outputs = num_ports - num_inputs
        
        # Use the existing permutation method for symmetry exploration
        # For CNOT: ports [0,1] are inputs, [2,3] are outputs
        # We can permute inputs among themselves and outputs among themselves
        
        return candidates
    
    def explore_symmetric_permutations(self, base_spec: Dict, 
                                      permute_groups: List[List[int]]) -> Dict:
        """
        Explore permutations within symmetric groups of ports
        
        Args:
            base_spec: Base specification
            permute_groups: List of port index groups to permute within
        
        Returns:
            Dictionary of SAT/UNSAT results
        """
        results = {}
        
        for group in permute_groups:
            print(f"\nExploring permutations for group: {group}")
            group_results = self.las_synth.solve_all_port_permutations(
                permute_ports=group,
                specification=base_spec,
                parallelism=4,
                shuffle=True
            )
            results[f'group_{group}'] = group_results
            
            # Analyze results
            sat_count = len(group_results["SAT"])
            unsat_count = len(group_results["UNSAT"])
            total = sat_count + unsat_count
            
            print(f"  SAT: {sat_count}/{total} ({sat_count/total*100:.1f}%)")
            print(f"  UNSAT: {unsat_count}/{total} ({unsat_count/total*100:.1f}%)")
            
            if sat_count > 0:
                print(f"  First SAT permutation: {group_results['SAT'][0]}")
        
        return results
    
    def explore_location_variations(self, base_spec: Dict, 
                                   port_variations: Dict[int, List[Dict]]) -> List[Dict]:
        """
        Explore variations in port locations
        
        Args:
            base_spec: Base specification
            port_variations: Dictionary mapping port index to list of possible port configs
        
        Returns:
            List of results for each variation
        """
        results = []
        
        # Generate all combinations of variations
        port_indices = list(port_variations.keys())
        variations = itertools.product(*[port_variations[i] for i in port_indices])
        
        for i, var_combo in enumerate(variations):
            if i >= 10:  # Limit to first 10 for testing
                break
                
            # Create new specification with varied ports
            new_spec = dict(base_spec)
            new_ports = list(base_spec['ports'])
            
            # Update specific ports
            for idx, port_idx in enumerate(port_indices):
                new_ports[port_idx] = var_combo[idx]
            
            new_spec['ports'] = new_ports
            
            print(f"\nTesting variation {i+1}:")
            print(f"  Ports: {new_ports}")
            
            # Time the solving
            start_time = time.time()
            result = self.las_synth.solve(specification=new_spec, print_detail=False)
            solve_time = time.time() - start_time
            
            status = "SAT" if result else "UNSAT"
            print(f"  Result: {status}, Time: {solve_time:.2f}s")
            
            results.append({
                'spec': new_spec,
                'result': result,
                'time': solve_time,
                'status': status
            })
        
        return results
    
    def analyze_performance(self, results: List[Dict]) -> Dict:
        """Analyze performance metrics from exploration results"""
        if not results:
            return {}
        
        sat_results = [r for r in results if r['status'] == 'SAT']
        unsat_results = [r for r in results if r['status'] == 'UNSAT']
        
        analysis = {
            'total': len(results),
            'sat_count': len(sat_results),
            'unsat_count': len(unsat_results),
            'sat_percentage': len(sat_results) / len(results) * 100 if results else 0,
        }
        
        if sat_results:
            sat_times = [r['time'] for r in sat_results]
            analysis['avg_sat_time'] = sum(sat_times) / len(sat_times)
            analysis['min_sat_time'] = min(sat_times)
            analysis['max_sat_time'] = max(sat_times)
            
            # Find best configuration (fastest solve)
            best_idx = sat_times.index(analysis['min_sat_time'])
            analysis['best_config'] = sat_results[best_idx]['spec']['ports']
        
        if unsat_results:
            unsat_times = [r['time'] for r in unsat_results]
            analysis['avg_unsat_time'] = sum(unsat_times) / len(unsat_times)
        
        return analysis


# Main exploration script
def main():
    # Initialize synthesizer
    KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"
    las_synth = LatticeSurgerySynthesizer(solver="kissat", kissat_dir=KISSAT_DIR)
    
    # Create explorer
    explorer = PortConfigurationExplorer(las_synth)
    
    # Base CNOT specification
    base_spec = {
        "max_i": 2,
        "max_j": 2,
        "max_k": 3,
        "ports": [
            {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
            {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
        ],
        "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
    }
    
    print("=" * 60)
    print("PORT CONFIGURATION EXPLORATION")
    print("=" * 60)
    
    # Strategy 1: Explore symmetric permutations
    # For CNOT, ports 0 and 1 are symmetric (inputs), ports 2 and 3 are symmetric (outputs)
    print("\n1. Exploring symmetric permutations within input/output groups:")
    print("-" * 50)
    
    perm_results = explorer.explore_symmetric_permutations(
        base_spec=base_spec,
        permute_groups=[[0, 1], [2, 3]]  # Permute inputs separately from outputs
    )
    
    # Strategy 2: Explore specific location variations
    print("\n\n2. Exploring location variations for bottom ports:")
    print("-" * 50)
    
    # Define variations for bottom ports (inputs)
    port_variations = {
        0: [  # Variations for port 0 (first input)
            {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [0, 0, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [1, 1, 0], "direction": "+K", "z_basis_direction": "J"},
        ],
        1: [  # Variations for port 1 (second input)
            {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [1, 1, 0], "direction": "+K", "z_basis_direction": "J"},
            {"location": [0, 0, 0], "direction": "+K", "z_basis_direction": "J"},
        ]
    }
    
    variation_results = explorer.explore_location_variations(
        base_spec=base_spec,
        port_variations=port_variations
    )
    
    # Analyze performance
    print("\n\n3. Performance Analysis:")
    print("-" * 50)
    
    # Combine all results for analysis
    all_results = variation_results
    
    if variation_results:
        analysis = explorer.analyze_performance(variation_results)
        
        print(f"Total configurations tested: {analysis['total']}")
        print(f"SAT configurations: {analysis['sat_count']} ({analysis['sat_percentage']:.1f}%)")
        print(f"UNSAT configurations: {analysis['unsat_count']}")
        
        if 'avg_sat_time' in analysis:
            print(f"\nSAT solving times:")
            print(f"  Average: {analysis['avg_sat_time']:.2f}s")
            print(f"  Minimum: {analysis['min_sat_time']:.2f}s")
            print(f"  Maximum: {analysis['max_sat_time']:.2f}s")
            
            print(f"\nBest configuration (fastest solve):")
            print(f"  Ports: {analysis['best_config']}")
            print(f"  Solve time: {analysis['min_sat_time']:.2f}s")
    
    # Strategy 3: Test your original configurations
    print("\n\n4. Testing your original configurations:")
    print("-" * 50)
    
    test_configs = [
        {
            "name": "Original (dictionary 0)",
            "spec": {
                "max_i": 2, "max_j": 2, "max_k": 3,
                "ports": [
                    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
                    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
                    {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
                    {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
                ],
                "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
            }
        },
        {
            "name": "Alternative (dictionary 2)",
            "spec": {
                "max_i": 2, "max_j": 2, "max_k": 3,
                "ports": [
                    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
                    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
                    {"location": [0, 0, 3], "direction": "-K", "z_basis_direction": "J"},
                    {"location": [1, 1, 3], "direction": "-K", "z_basis_direction": "J"},
                ],
                "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
            }
        },
        {
            "name": "Different basis (dictionary 3)",
            "spec": {
                "max_i": 2, "max_j": 2, "max_k": 3,
                "ports": [
                    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "I"},
                    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "I"},
                    {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "I"},
                    {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "I"},
                ],
                "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
            }
        }
    ]
    
    for test in test_configs:
        print(f"\nTesting {test['name']}:")
        print(f"  Ports: {test['spec']['ports']}")
        
        start_time = time.time()
        result = las_synth.solve(specification=test['spec'], print_detail=False)
        solve_time = time.time() - start_time
        
        if result:
            print(f"  Result: SAT, Time: {solve_time:.2f}s")
            # Save the result
            result = result.after_default_optimizations()
            result.save_lasre(f"exploration/{test['name'].replace(' ', '_')}.lasre.json")
            result.to_3d_model_gltf(f"exploration/{test['name'].replace(' ', '_')}.gltf", attach_axes=True)
        else:
            print(f"  Result: UNSAT, Time: {solve_time:.2f}s")
    
    print("\n" + "=" * 60)
    print("Exploration complete!")
    print("=" * 60)


if __name__ == "__main__":
    import os
    os.makedirs("exploration", exist_ok=True)
    main()