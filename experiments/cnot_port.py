
from lassynth import LatticeSurgerySynthesizer
from research.port_gen import AutoPortSynthesizer

spec = {
  "max_i": 2, "max_j": 2, "max_k": 3,
  "port_requirements": {
    "input_ports": [
      {"type": "logical_input", "direction": "+K", "z_basis_direction": "J"},
      {"type": "logical_input", "direction": "+K", "z_basis_direction": "J"}
    ],
    "output_ports": [
      {"type": "logical_output", "direction": "-K", "z_basis_direction": "J"},
      {"type": "logical_output", "direction": "-K", "z_basis_direction": "J"}
    ]
  },
  "stabilizers": ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
}

auto_synth = AutoPortSynthesizer(solver="kissat", kissat_dir="../../../kissat/build")

# This will automatically find good port configurations!
result, port_config = auto_synth.solve_with_auto_ports(
    spec,
    port_exploration_strategy="symmetry_aware", 
    max_configs_to_try=20,
    print_progress=True
)

if result:
    print("Found solution!")
    print("Automatically discovered port configuration:")
    for i, port in enumerate(port_config['ports']):
        print(f"  Port {i}: {port}")
else:
    print("No solution found")
