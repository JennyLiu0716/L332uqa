
from lassynth import LatticeSurgerySynthesizer

input_dict = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict["ports"] = [
    # {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    # {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    # {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
    # {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [1, 1, 3], "direction": "-K", "z_basis_direction": "J"},
    {"location": [0, 0, 3], "direction": "-K", "z_basis_direction": "J"},
]
input_dict["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
# Note that we use a . for an identity in a stabilizer

las_synth = LatticeSurgerySynthesizer()
result = las_synth.solve(specification=input_dict)
print(result.lasre)
result = result.after_default_optimizations()
result.save_lasre("cnot.lasre.json")
result.to_3d_model_gltf("cnot.gltf", attach_axes=True)
result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)

# las_synth = LatticeSurgerySynthesizer(solver="kissat", kissat_dir="../../../../kissat/build")
# # you need to add the kissat dir based on where kissat is on your computer

# result = las_synth.solve(
#     specification=input_dict,
#     print_detail=True,
#     dimacs_file_name="cnot",
#     sat_log_file_name="cnot"
# )