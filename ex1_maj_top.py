from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesizer
import time
# from lassynth import LatticeSurgerySynthesizer


# KISSAT_DIR = "/usr/local/bin/"  # change this to yours
KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"

# 8 8 5 - 3
# 4 4 5 - 4

SPECS = {
    "maj": {
        "max_i": 4,
        "max_j": 4,
        "max_k": 8,
        "ports": [
            {"location": [0, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "C_in"},
            {"location": [3, 3, 5], "direction": "-K", "z_basis_direction": "J", "function": "a^prime"},
            {"location": [3, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [3, 3, 0], "direction": "+K", "z_basis_direction": "J", "function": "a"},
            {"location": [0, 3, 5], "direction": "-K", "z_basis_direction": "J", "function": "t^prime"},
            {"location": [1, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [0, 3, 0], "direction": "+K", "z_basis_direction": "J", "function": "t"},
            {"location": [2, 2, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [0, 0, 5], "direction": "-K", "z_basis_direction": "J", "function": "C_out"}
        ],
        "stabilizers": [
            "X...XXX.X",
            "Z.Z....XZ",
            ".XX.XXX.X",
            ".ZZ......",
            "...XXX...",
            "...Z.Z.XZ",
            "....ZZ...",
            "......ZXZ",
            ".......ZX"
        ]
    }
}

SPECS4 = {
    "maj": {
        "max_i": 2,
        "max_j": 2,
        "max_k": 8,
        "ports": [
            {"location": [0, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "C_in"},
            {"location": [0, 0, 8], "direction": "-K", "z_basis_direction": "J", "function": "a^prime"},
            {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "a"},
            {"location": [0, 1, 8], "direction": "-K", "z_basis_direction": "J", "function": "t^prime"},
            {"location": [1, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [0, 1, 1], "direction": "-J", "z_basis_direction": "K", "function": "t"},
            {"location": [1, 0, 1], "direction": "-I", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [1, 0, 8], "direction": "-K", "z_basis_direction": "J", "function": "C_out"}
        ],
        "stabilizers": [
            "X...XXX.X",
            "Z.Z....XZ",
            ".XX.XXX.X",
            ".ZZ......",
            "...XXX...",
            "...Z.Z.XZ",
            "....ZZ...",
            "......ZXZ",
            ".......ZX"
        ]
    }
}

SPECS3 = {
    "maj": {
        "max_i": 5,
        "max_j": 5,
        "max_k": 5,
        "ports": [
            {"location": [0, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "C_in"},
            {"location": [0, 0, 5], "direction": "-K", "z_basis_direction": "J", "function": "a^prime"},
            {"location": [1, 0, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [0, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "a"},
            {"location": [0, 1, 5], "direction": "-K", "z_basis_direction": "J", "function": "t^prime"},
            {"location": [1, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [2, 1, 0], "direction": "+K", "z_basis_direction": "J", "function": "t"},
            {"location": [1, 2, 0], "direction": "+K", "z_basis_direction": "J", "function": "CCZ"},
            {"location": [1, 0, 5], "direction": "-K", "z_basis_direction": "J", "function": "C_out"}
        ],
        "stabilizers": [
            "X...XXX.X",
            "Z.Z....XZ",
            ".XX.XXX.X",
            ".ZZ......",
            "...XXX...",
            "...Z.Z.XZ",
            "....ZZ...",
            "......ZXZ",
            ".......ZX"
        ]
    }
}


SPECS2 = {
    "maj": {
        "max_i": 4,
        "max_j": 4,
        "max_k": 5,
        "ports": [
            {"location": [2, 4, 1], "direction": "-J", "z_basis_direction": "I", "function": "C_in"},
            {"location": [0, 1, 0], "direction": "+I", "z_basis_direction": "K", "function": "a^prime"},
            {"location": [1, 4, 4], "direction": "-J", "z_basis_direction": "I", "function": "CCZ"},
            {"location": [4, 1, 0], "direction": "-I", "z_basis_direction": "K", "function": "a"},
            {"location": [0, 1, 1], "direction": "+I", "z_basis_direction": "K", "function": "t^prime"},
            {"location": [1, 4, 3], "direction": "-J", "z_basis_direction": "I", "function": "CCZ"},
            {"location": [4, 1, 1], "direction": "-I", "z_basis_direction": "K", "function": "t"},
            {"location": [1, 4, 2], "direction": "-J", "z_basis_direction": "I", "function": "CCZ"},
            {"location": [2, 0, 1], "direction": "+J", "z_basis_direction": "I", "function": "C_out"}
        ],
        "stabilizers": [
            "X...XXX.X",
            "Z.Z....XZ",
            ".XX.XXX.X",
            ".ZZ......",
            "...XXX...",
            "...Z.Z.XZ",
            "....ZZ...",
            "......ZXZ",
            ".......ZX"
        ]
    }
}
def majority_gate():
    solver = LatticeSurgerySynthesizer(
        solver="kissat",
        kissat_dir=KISSAT_DIR)
    result = solver.solve(specification=SPECS["maj"])
    result = result.after_default_optimizations()
    result.save_lasre("majority_gate.lasre.json")
    # result.to_3d_model_gltf("majority_gate.gltf", 
    #                         stabilizer=0, rm_dir=":+I", attach_axes=True)
    # result.to_3d_model_gltf("majority_gate.gltf", 
    #                         stabilizer=0, attach_axes=True)
    result.to_3d_model_gltf("majority_gate.gltf", attach_axes=True)
    result.verify_stabilizers_stimzx(specification=SPECS["maj"], print_stabilizers=True)

def majority_gate_opdepth():
    start_time = time.time()
    solver = LatticeSurgerySynthesizer(
        solver="kissat",
        kissat_dir=KISSAT_DIR)
    result = solver.optimize_depth(specification=SPECS4["maj"],print_detail=True)
    result = result.after_default_optimizations()
    result.save_lasre("majority_gate_op.lasre.json")
    result.to_3d_model_gltf("majority_gate_op.gltf", attach_axes=True)
    result.verify_stabilizers_stimzx(specification=SPECS4["maj"], print_stabilizers=True)
    print('depth after optimization',result.get_depth())
    runtime = time.time() - start_time
    print('runtime',runtime)

def majority_gate_nonopdepth():
    start_time = time.time()
    solver = LatticeSurgerySynthesizer(
        solver="kissat",
        kissat_dir=KISSAT_DIR)
    result = solver.optimize_depth(specification=SPECS2["maj"],print_detail=True)
    result = result.after_default_optimizations()
    result.save_lasre("majority_gate_nop.lasre.json")
    result.to_3d_model_gltf("majority_gate_nop.gltf", attach_axes=True)
    result.verify_stabilizers_stimzx(specification=SPECS2["maj"], print_stabilizers=True)
    print('depth without optimization',result.get_depth())
    runtime = time.time() - start_time
    print('runtime',runtime)

if __name__ == "__main__":
    # majority_gate_nonopdepth()
    majority_gate_opdepth()
    # majority_gate()
