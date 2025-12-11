from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesizer
KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"
import itertools

input_dict = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict["ports"] = [
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    # {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
    # {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
    {"location": [1, 2, 1], "direction": "-J", "z_basis_direction": "K"},
    {"location": [0, 2, 2], "direction": "-J", "z_basis_direction": "K"},
]
input_dict["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]

input_dict3 = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict3["ports"] = [
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "I"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "I"},
    {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "I"},
    {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "I"},
]
input_dict3["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]

###############################################################################
input_dict0 = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict0["ports"] = [
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [1, 0, 3], "direction": "-K", "z_basis_direction": "J"},
    {"location": [0, 1, 3], "direction": "-K", "z_basis_direction": "J"},
]
input_dict0["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
#########################################################################

input_dict2 = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict2["ports"] = [
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 0, 3], "direction": "-K", "z_basis_direction": "J"},
    {"location": [1, 1, 3], "direction": "-K", "z_basis_direction": "J"},
]
input_dict2["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]
################################################################################
input_dict4 = {
  "max_i": 2, "max_j": 2, "max_k": 3
}
input_dict4["ports"] = [
    {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J"},
    {"location": [1, 2, 1], "direction": "-J", "z_basis_direction": "K"},
    {"location": [0, 2, 3], "direction": "-J", "z_basis_direction": "K"},
]
input_dict4["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]

# Note that we use a . for an identity in a stabilizer

# las_synth = LatticeSurgerySynthesizer()
# result = las_synth.solve(specification=input_dict0)
# result = result.after_default_optimizations()
# result.save_lasre("exoutput/cnot_z3_p.lasre.json")
# result.to_3d_model_gltf("exoutput/cnot_z3_p.gltf", attach_axes=True)
# result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)

las_synth = LatticeSurgerySynthesizer(solver="kissat", kissat_dir=KISSAT_DIR)
result = las_synth.solve(specification=input_dict4)
result = result.after_default_optimizations()
result.save_lasre("exoutput/cnot_kis.lasre_dic4.json")
result.to_3d_model_gltf("exoutput/cnot_kis_dic4.gltf", attach_axes=True)
result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)

# las_synth = LatticeSurgerySynthesizer()
# result = las_synth.solve(specification=input_dict2)
# result = result.after_default_optimizations()
# result.save_lasre("exoutput/cnot2_z3.lasre.json")
# result.to_3d_model_gltf("exoutput/cnot2_z3.gltf", attach_axes=True)
# result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)

# las_synth = LatticeSurgerySynthesizer(solver="kissat", kissat_dir=KISSAT_DIR)
# result = las_synth.solve(specification=input_dict2)
# result = result.after_default_optimizations()
# result.save_lasre("exoutput/cnot2_kis.lasre.json")
# result.to_3d_model_gltf("exoutput/cnot2_kis.gltf", attach_axes=True)
# result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)

def generate_ports(max_i, max_j, max_k):
    ports = []
    # 6 faces in total
    # bottom & top
    for i in range(max_i):
        for j in range(max_j):
            ports.append({"location": [i, j, 0], "direction": "+K", "z_basis_direction": "U"})
            ports.append({"location": [i, j, max_k], "direction": "-K", "z_basis_direction": "U"})

    # front & back
    for j in range(max_j):
        for k in range(max_k+1):
            ports.append({"location": [0, j, k], "direction": "+I", "z_basis_direction": "U"})
            ports.append({"location": [max_i-1, j, k], "direction": "-I", "z_basis_direction": "U"})
    # left & right
    for i in range(max_i):
        for k in range(max_k+1):
            ports.append({"location": [i, 0, k], "direction": "+J", "z_basis_direction": "U"})
            ports.append({"location": [i, max_j-1, k], "direction": "-J", "z_basis_direction": "U"})
    return ports
