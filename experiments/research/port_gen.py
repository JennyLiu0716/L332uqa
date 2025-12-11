from lassynth import LatticeSurgerySynthesizer
import itertools
import math

class PortConfigurationGenerator:
    def __init__(self, max_i, max_j, max_k):
        self.max_i = max_i
        self.max_j = max_j  
        self.max_k = max_k
        
    def generate_configurations(self, port_requirements, strategy="symmetry_aware"):
        """Generate promising port configurations"""
        if strategy == "symmetry_aware":
            return self._generate_symmetry_aware_configs(port_requirements)
        elif strategy == "spatial_compact":
            return self._generate_spatial_compact_configs(port_requirements)
        elif strategy == "stabilizer_aligned":
            return self._generate_stabilizer_aligned_configs(port_requirements)
        else:
            return self._generate_brute_force_configs(port_requirements)
    
    def _generate_symmetry_aware_configs(self, port_requirements):
        """Generate configurations respecting symmetry"""
        configs = []
        
        # Identify symmetric port groups
        input_groups = self._group_symmetric_ports(port_requirements["input_ports"])
        output_groups = self._group_symmetric_ports(port_requirements["output_ports"])
        
        # Generate base patterns
        base_patterns = self._generate_base_patterns(len(input_groups), len(output_groups))
        
        for pattern in base_patterns:
            # Expand pattern to concrete port assignments
            concrete_configs = self._expand_pattern_to_ports(pattern, input_groups, output_groups)
            configs.extend(concrete_configs)
            
        return self._rank_configurations(configs)
    
    def _group_symmetric_ports(self, ports):
        """Group ports that are functionally symmetric"""
        groups = {}
        
        for i, port in enumerate(ports):
            # Create a key based on port properties that determine symmetry
            key = (port.get('type', 'unknown'), 
                   port.get('direction', '+K'), 
                   port.get('z_basis_direction', 'J'))
            
            if key not in groups:
                groups[key] = []
            groups[key].append(i)
            
        return list(groups.values())
    
    def _generate_base_patterns(self, n_input_groups, n_output_groups):
        """Generate base spatial patterns for the given number of groups"""
        patterns = []
        
        # Pattern 1: Linear arrangement
        if n_input_groups <= self.max_i and n_output_groups <= self.max_i:
            patterns.append({
                'type': 'linear',
                'input_positions': [(i, 0) for i in range(n_input_groups)],
                'output_positions': [(i, self.max_j-1) for i in range(n_output_groups)]
            })
        
        # Pattern 2: Grid arrangement
        if n_input_groups <= 2 and n_output_groups <= 2:
            patterns.append({
                'type': 'grid',
                'input_positions': [(0, 0), (1, 0)][:n_input_groups],
                'output_positions': [(0, 1), (1, 1)][:n_output_groups]
            })
            
        # Pattern 3: Corner arrangement
        patterns.append({
            'type': 'corner', 
            'input_positions': [(0, 0)] * n_input_groups,  # Will be varied
            'output_positions': [(self.max_i-1, self.max_j-1)] * n_output_groups
        })
        
        return patterns
    
    def _expand_pattern_to_ports(self, pattern, input_groups, output_groups):
        """Expand a base pattern to concrete port configurations"""
        configs = []
        
        # Generate variations of the pattern
        variations = self._generate_pattern_variations(pattern)
        
        for variation in variations:
            config = {'ports': []}
            port_index = 0
            
            # Assign input ports
            for group_idx, group in enumerate(input_groups):
                for port_in_group in group:
                    if group_idx < len(variation['input_positions']):
                        i, j = variation['input_positions'][group_idx]
                        config['ports'].append({
                            'location': [i, j, 0],  # Inputs at time 0
                            'direction': '+K',
                            'z_basis_direction': 'J'
                        })
                    port_index += 1
            
            # Assign output ports  
            for group_idx, group in enumerate(output_groups):
                for port_in_group in group:
                    if group_idx < len(variation['output_positions']):
                        i, j = variation['output_positions'][group_idx]
                        config['ports'].append({
                            'location': [i, j, self.max_k-1],  # Outputs at max time
                            'direction': '-K', 
                            'z_basis_direction': 'J'
                        })
                    port_index += 1
                    
            configs.append(config)
            
        return configs
    
    def _generate_pattern_variations(self, pattern):
        """Generate spatial variations of a base pattern"""
        variations = []
        
        if pattern['type'] == 'linear':
            # Try different rows for linear arrangement
            for j in range(self.max_j):
                variation = pattern.copy()
                variation['input_positions'] = [(i, j) for i, _ in pattern['input_positions']]
                variation['output_positions'] = [(i, j) for i, _ in pattern['output_positions']]
                variations.append(variation)
                
        elif pattern['type'] == 'grid':
            # Grid has fixed structure
            variations.append(pattern)
            
        elif pattern['type'] == 'corner':
            # Try different corners
            corners = [(0, 0), (0, self.max_j-1), (self.max_i-1, 0), (self.max_i-1, self.max_j-1)]
            for input_corner in corners:
                for output_corner in corners:
                    if input_corner != output_corner:
                        variation = pattern.copy()
                        variation['input_positions'] = [input_corner] * len(pattern['input_positions'])
                        variation['output_positions'] = [output_corner] * len(pattern['output_positions'])
                        variations.append(variation)
                        
        return variations
    
    def _generate_spatial_compact_configs(self, port_requirements):
        """Generate spatially compact configurations"""
        configs = []
        
        # Try different spatial arrangements
        arrangements = [
            self._grid_arrangement(port_requirements),
            self._line_arrangement(port_requirements), 
            self._corner_arrangement(port_requirements),
            self._center_arrangement(port_requirements)
        ]
        
        for arrangement in arrangements:
            if arrangement:  # Skip None arrangements
                configs.extend(self._generate_variations(arrangement))
            
        return self._rank_by_compactness(configs)
    
    def _grid_arrangement(self, port_requirements):
        """Arrange ports in a grid pattern"""
        n_inputs = len(port_requirements["input_ports"])
        n_outputs = len(port_requirements["output_ports"])
        
        if n_inputs + n_outputs > self.max_i * self.max_j:
            return None  # Too many ports for grid
            
        config = {'ports': []}
        
        # Place inputs in first row, outputs in last row
        for i in range(min(n_inputs, self.max_i)):
            config['ports'].append({
                'location': [i, 0, 0],
                'direction': '+K',
                'z_basis_direction': 'J'
            })
            
        for i in range(min(n_outputs, self.max_i)):
            config['ports'].append({
                'location': [i, self.max_j-1, self.max_k-1],
                'direction': '-K',
                'z_basis_direction': 'J'
            })
            
        return config
    
    def _line_arrangement(self, port_requirements):
        """Arrange ports in a line"""
        n_inputs = len(port_requirements["input_ports"])
        n_outputs = len(port_requirements["output_ports"])
        
        config = {'ports': []}
        
        # Place all ports in a single row
        row = self.max_j // 2  # Middle row
        
        for i in range(min(n_inputs, self.max_i)):
            config['ports'].append({
                'location': [i, row, 0],
                'direction': '+K', 
                'z_basis_direction': 'J'
            })
            
        for i in range(min(n_outputs, self.max_i)):
            config['ports'].append({
                'location': [i + n_inputs, row, self.max_k-1],
                'direction': '-K',
                'z_basis_direction': 'J'
            })
            
        return config
    
    def _corner_arrangement(self, port_requirements):
        """Arrange ports in corners"""
        n_inputs = len(port_requirements["input_ports"])
        n_outputs = len(port_requirements["output_ports"])
        
        config = {'ports': []}
        
        corners = [(0, 0), (self.max_i-1, 0), (0, self.max_j-1), (self.max_i-1, self.max_j-1)]
        
        # Place inputs in first two corners, outputs in last two corners
        for i in range(min(n_inputs, 2)):
            config['ports'].append({
                'location': [corners[i][0], corners[i][1], 0],
                'direction': '+K',
                'z_basis_direction': 'J'
            })
            
        for i in range(min(n_outputs, 2)):
            config['ports'].append({
                'location': [corners[2+i][0], corners[2+i][1], self.max_k-1],
                'direction': '-K',
                'z_basis_direction': 'J'
            })
            
        return config
    
    def _center_arrangement(self, port_requirements):
        """Arrange ports in center"""
        n_inputs = len(port_requirements["input_ports"])
        n_outputs = len(port_requirements["output_ports"])
        
        config = {'ports': []}
        
        center_i = self.max_i // 2
        center_j = self.max_j // 2
        
        # Place ports around center
        positions = [(center_i, center_j), (center_i-1, center_j), (center_i, center_j-1), (center_i-1, center_j-1)]
        
        for i in range(min(n_inputs, len(positions))):
            config['ports'].append({
                'location': [positions[i][0], positions[i][1], 0],
                'direction': '+K',
                'z_basis_direction': 'J'
            })
            
        for i in range(min(n_outputs, len(positions))):
            pos_idx = (i + n_inputs) % len(positions)
            config['ports'].append({
                'location': [positions[pos_idx][0], positions[pos_idx][1], self.max_k-1],
                'direction': '-K', 
                'z_basis_direction': 'J'
            })
            
        return config
    
    def _generate_variations(self, base_config):
        """Generate spatial variations of a base configuration"""
        variations = [base_config]
        
        # Simple variation: shift all ports by 1 in i and j directions
        for di in [-1, 0, 1]:
            for dj in [-1, 0, 1]:
                if di == 0 and dj == 0:
                    continue
                    
                variation = {'ports': []}
                valid = True
                
                for port in base_config['ports']:
                    new_i = port['location'][0] + di
                    new_j = port['location'][1] + dj
                    
                    if 0 <= new_i < self.max_i and 0 <= new_j < self.max_j:
                        new_port = port.copy()
                        new_port['location'] = [new_i, new_j, port['location'][2]]
                        variation['ports'].append(new_port)
                    else:
                        valid = False
                        break
                        
                if valid:
                    variations.append(variation)
                    
        return variations
    
    def _generate_stabilizer_aligned_configs(self, port_requirements, stabilizers=None):
        """Generate configurations aligned with stabilizer patterns"""
        # For now, use spatial compact as fallback
        return self._generate_spatial_compact_configs(port_requirements)
    
    def _generate_brute_force_configs(self, port_requirements):
        """Generate configurations by sampling the space"""
        n_inputs = len(port_requirements["input_ports"])
        n_outputs = len(port_requirements["output_ports"])
        total_ports = n_inputs + n_outputs
        
        configs = []
        
        # Generate some random samples
        for _ in range(min(20, 2**(total_ports))):  # Limit number of samples
            config = {'ports': []}
            used_positions = set()
            
            # Assign input ports
            for i in range(n_inputs):
                while True:
                    pos = (math.randint(0, self.max_i-1), 
                           math.random.randint(0, self.max_j-1))
                    if pos not in used_positions:
                        used_positions.add(pos)
                        config['ports'].append({
                            'location': [pos[0], pos[1], 0],
                            'direction': '+K',
                            'z_basis_direction': 'J'
                        })
                        break
                        
            # Assign output ports
            for i in range(n_outputs):
                while True:
                    pos = (math.random.randint(0, self.max_i-1),
                           math.random.randint(0, self.max_j-1))
                    if pos not in used_positions:
                        used_positions.add(pos)
                        config['ports'].append({
                            'location': [pos[0], pos[1], self.max_k-1],
                            'direction': '-K',
                            'z_basis_direction': 'J'
                        })
                        break
                        
            configs.append(config)
            
        return configs
    
    def _rank_configurations(self, configs):
        """Rank configurations by spatial compactness"""
        return self._rank_by_compactness(configs)
    
    def _rank_by_compactness(self, configs):
        """Rank configurations by spatial compactness"""
        scored = []
        
        for config in configs:
            score = self._calculate_compactness(config)
            scored.append((config, score))
            
        return sorted(scored, key=lambda x: x[1], reverse=True)
    
    def _calculate_compactness(self, config):
        """Calculate spatial compactness of a configuration"""
        if not config['ports']:
            return 0
            
        i_coords = [p['location'][0] for p in config['ports']]
        j_coords = [p['location'][1] for p in config['ports']]
        
        span_i = max(i_coords) - min(i_coords) + 1
        span_j = max(j_coords) - min(j_coords) + 1
        
        area = span_i * span_j
        max_area = self.max_i * self.max_j
        
        return 1.0 - (area / max_area)


class ConfigurationRanker:
    def __init__(self, max_i, max_j, max_k):
        self.max_i = max_i
        self.max_j = max_j
        self.max_k = max_k
        
    def rank_configurations(self, configs, ranking_strategy="comprehensive"):
        """Rank port configurations by quality"""
        if ranking_strategy == "comprehensive":
            return self._comprehensive_rank(configs)
        elif ranking_strategy == "spatial_first":
            return self._spatial_first_rank(configs)
        elif ranking_strategy == "temporal_first":
            return self._temporal_first_rank(configs)
        else:
            return [(config, 1.0) for config in configs]  # Default: no ranking
    
    def _comprehensive_rank(self, configs):
        """Comprehensive ranking considering multiple factors"""
        scored_configs = []
        
        for config in configs:
            score = 0
            
            # Spatial compactness (higher is better)
            compactness = self._calculate_spatial_compactness(config)
            score += compactness * 0.4
            
            # Temporal alignment (higher is better)  
            alignment = self._calculate_temporal_alignment(config)
            score += alignment * 0.3
            
            # Boundary utilization (balanced is better)
            boundary_balance = self._calculate_boundary_balance(config)
            score += boundary_balance * 0.2
            
            # Symmetry preservation (higher is better)
            symmetry = self._calculate_symmetry_preservation(config)
            score += symmetry * 0.1
            
            scored_configs.append((config, score))
            
        # Sort by descending score
        return sorted(scored_configs, key=lambda x: x[1], reverse=True)
    
    def _spatial_first_rank(self, configs):
        """Rank primarily by spatial compactness"""
        scored_configs = []
        
        for config in configs:
            score = self._calculate_spatial_compactness(config)
            scored_configs.append((config, score))
            
        return sorted(scored_configs, key=lambda x: x[1], reverse=True)
    
    def _temporal_first_rank(self, configs):
        """Rank primarily by temporal alignment"""
        scored_configs = []
        
        for config in configs:
            score = self._calculate_temporal_alignment(config)
            scored_configs.append((config, score))
            
        return sorted(scored_configs, key=lambda x: x[1], reverse=True)
    
    def _calculate_spatial_compactness(self, config):
        """Calculate how compact the spatial arrangement is"""
        if not config['ports']:
            return 0
            
        # Get all spatial coordinates
        locations = [port['location'] for port in config['ports']]
        
        # Calculate bounding box
        i_coords = [loc[0] for loc in locations]
        j_coords = [loc[1] for loc in locations]
        
        bbox_size = (max(i_coords) - min(i_coords) + 1) * (max(j_coords) - min(j_coords) + 1)
        
        # Normalize: smaller bounding box = higher score
        max_possible = self.max_i * self.max_j
        return 1.0 - (bbox_size / max_possible)
    
    def _calculate_temporal_alignment(self, config):
        """Calculate how well ports are aligned temporally"""
        # Group ports by time slice
        time_slices = {}
        for port in config['ports']:
            k = port['location'][2]
            if k not in time_slices:
                time_slices[k] = 0
            time_slices[k] += 1
            
        # Prefer balanced distribution across time slices
        if len(time_slices) == 0:
            return 0
            
        avg_ports_per_slice = len(config['ports']) / len(time_slices)
        variance = sum((count - avg_ports_per_slice) ** 2 for count in time_slices.values())
        
        # Lower variance = higher score
        max_variance = len(config['ports']) ** 2  # Worst case: all ports in one slice
        return 1.0 - (variance / max_variance)
    
    def _calculate_boundary_balance(self, config):
        """Calculate how well ports are distributed across boundaries"""
        # Count ports on each boundary
        boundaries = {'left': 0, 'right': 0, 'bottom': 0, 'top': 0}
        
        for port in config['ports']:
            i, j, k = port['location']
            if i == 0:
                boundaries['left'] += 1
            if i == self.max_i - 1:
                boundaries['right'] += 1
            if j == 0:
                boundaries['bottom'] += 1
            if j == self.max_j - 1:
                boundaries['top'] += 1
                
        # Calculate balance (lower variance is better)
        counts = list(boundaries.values())
        if not counts:
            return 0
            
        avg = sum(counts) / len(counts)
        variance = sum((c - avg) ** 2 for c in counts) / len(counts)
        
        return 1.0 - min(variance, 1.0)  # Normalize
    
    def _calculate_symmetry_preservation(self, config):
        """Calculate how well symmetry is preserved"""
        # Simple symmetry check: see if inputs and outputs have similar spatial patterns
        inputs = [p for p in config['ports'] if p['location'][2] == 0]
        outputs = [p for p in config['ports'] if p['location'][2] == self.max_k - 1]
        
        if not inputs or not outputs:
            return 0.5  # Neutral score
            
        # Calculate centroid of inputs and outputs
        input_centroid = (
            sum(p['location'][0] for p in inputs) / len(inputs),
            sum(p['location'][1] for p in inputs) / len(inputs)
        )
        output_centroid = (
            sum(p['location'][0] for p in outputs) / len(outputs),
            sum(p['location'][1] for p in outputs) / len(outputs)
        )
        
        # Distance between centroids (closer is more symmetric)
        distance = math.sqrt(
            (input_centroid[0] - output_centroid[0]) ** 2 +
            (input_centroid[1] - output_centroid[1]) ** 2
        )
        
        max_distance = math.sqrt(self.max_i ** 2 + self.max_j ** 2)
        return 1.0 - (distance / max_distance)


class AutoPortSynthesizer(LatticeSurgerySynthesizer):
    def __init__(self, solver="kissat", kissat_dir=None):
        super().__init__(solver, kissat_dir)
        self.port_generator = PortConfigurationGenerator(2, 2, 3)  # Default sizes
        self.config_ranker = ConfigurationRanker(2, 2, 3)
        
    def solve_with_auto_ports(self, specification, 
                            port_exploration_strategy="symmetry_aware",
                            max_configs_to_try=50,
                            print_progress=True):
        """Main method: solve with automatic port configuration"""
        
        # Step 1: Parse port requirements
        port_reqs = self._parse_port_requirements(specification)
        
        # Update generator with actual dimensions
        self.port_generator = PortConfigurationGenerator(
            specification["max_i"], 
            specification["max_j"], 
            specification["max_k"]
        )
        self.config_ranker = ConfigurationRanker(
            specification["max_i"], 
            specification["max_j"], 
            specification["max_k"]
        )
        
        # Step 2: Generate candidate configurations
        if print_progress:
            print("Generating port configurations...")
            
        candidate_configs = self.port_generator.generate_configurations(
            port_reqs, strategy=port_exploration_strategy
        )
        
        # If configurations are already ranked, use them directly
        if candidate_configs and isinstance(candidate_configs[0], tuple):
            ranked_configs = candidate_configs[:max_configs_to_try]
        else:
            # Step 3: Rank configurations
            if print_progress:
                print(f"Ranking {len(candidate_configs)} configurations...")
                
            ranked_configs = self.config_ranker.rank_configurations(candidate_configs)
        
        # Step 4: Try configurations in order
        if print_progress:
            print(f"Trying top {min(len(ranked_configs), max_configs_to_try)} configurations...")
            
        for i, (config, score) in enumerate(ranked_configs[:max_configs_to_try]):
            if print_progress:
                print(f"Trying configuration {i+1} (score: {score:.3f})...")
                
            # Create specification with this port configuration
            test_spec = self._create_spec_with_ports(specification, config)
            
            # Try to solve
            result = self.solve(test_spec, print_detail=False)
            
            if result:
                if print_progress:
                    print(f"✅ Found solution with configuration {i+1}!")
                return result, config  # Return both solution and port config
        
        if print_progress:
            print("❌ No solution found with automatic port configuration")
        return None, None
    
    def _parse_port_requirements(self, specification):
        """Extract port requirements from specification"""
        if "port_requirements" in specification:
            return specification["port_requirements"]
        else:
            # Fallback: infer from stabilizers
            return self._infer_port_requirements(specification)
    
    def _infer_port_requirements(self, specification):
        """Infer port requirements from stabilizers when not explicitly given"""
        if "stabilizers" not in specification or not specification["stabilizers"]:
            # Default fallback
            return {
                "input_ports": [
                    {"type": "logical_input", "direction": "+K", "z_basis_direction": "J"},
                    {"type": "logical_input", "direction": "+K", "z_basis_direction": "J"}
                ],
                "output_ports": [
                    {"type": "logical_output", "direction": "-K", "z_basis_direction": "J"},
                    {"type": "logical_output", "direction": "-K", "z_basis_direction": "J"}
                ]
            }
            
        n_ports = len(specification["stabilizers"][0])  # Length of first stabilizer
        
        # Simple heuristic: assume first half are inputs, second half are outputs
        split_index = n_ports // 2
        
        return {
            "input_ports": [
                {"type": "logical_input", "direction": "+K", "z_basis_direction": "J"}
                for _ in range(split_index)
            ],
            "output_ports": [
                {"type": "logical_output", "direction": "-K", "z_basis_direction": "J"}  
                for _ in range(n_ports - split_index)
            ]
        }
    
    def _create_spec_with_ports(self, specification, port_config):
        """Create a new specification with the given port configuration"""
        new_spec = dict(specification)
        new_spec["ports"] = port_config['ports']
        return new_spec


class AutoPortEvaluator:
    def __init__(self):
        self.manual_results = []
        self.auto_results = []
    
    def compare_approaches(self, test_specifications):
        """Compare manual vs automatic port configuration"""
        for spec in test_specifications:
            # Manual approach (current method)
            manual_time, manual_success = self._test_manual(spec)
            
            # Automatic approach (your method)  
            auto_time, auto_success = self._test_auto(spec)
            
            print(f"Spec: {spec['name']}")
            print(f"  Manual: {manual_success} in {manual_time:.2f}s")
            print(f"  Auto: {auto_success} in {auto_time:.2f}s")
            print(f"  Improvement: {auto_success and (not manual_success)}")
    
    def _test_manual(self, specification):
        """Test with manually specified ports"""
        # This would use the original synthesizer with fixed ports
        pass
        
    def _test_auto(self, specification): 
        """Test with automatic port configuration"""
        # This would use your AutoPortSynthesizer
        pass