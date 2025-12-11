import json
import time
from lassynth import LatticeSurgerySynthesizer

# KISSAT_DIR = "/usr/local/bin/"  # change this to yours
KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"

def graph_state_lassynth(edges,
                         n_q: int = 8,
                         starting_depth: int = 3,
                         index=-1,
                         wdir=""):

    data = {
        "max_i":
        n_q,
        "max_j":
        2,
        "max_k":
        starting_depth,
        "ports": [{
            "location": [i, 0, starting_depth],
            "direction": "-K",
            "z_basis_direction": "I",
        } for i in range(n_q)]
    }

    # stabilizers are X on qubit and Z on all its neighbors
    data["stabilizers"] = []
    for i in range(n_q):
        stab = "." * i + "X" + "." * (n_q - i - 1)
        for edge in edges:
            if edge[0] == i:
                stab = stab[:edge[1]] + "Z" + stab[edge[1] + 1:]
            if edge[1] == i:
                stab = stab[:edge[0]] + "Z" + stab[edge[0] + 1:]
        data["stabilizers"].append(stab)

    solver = LatticeSurgerySynthesizer(solver="kissat",
                                                kissat_dir=KISSAT_DIR)
    result = solver.optimize_depth(
        specification=data,
        start_depth=starting_depth,
        print_detail=False, # set to true for more information
        # dimacs_file_name_prefix=wdir + str(index), # uncomment to save files
        # sat_log_file_name_prefix=wdir + str(index),
        )
    result = result.after_default_optimizations()

    # las_synth = LatticeSurgerySynthesizer()
    # result = las_synth.solve(specification=data)
    # result = result.after_default_optimizations()

    result.save_lasre(wdir + str(index) + ".lasre.json") # uncomment for file
    result.to_3d_model_gltf("graph_14.gltf", attach_axes=True)
    result.verify_stabilizers_stimzx(specification=data, print_stabilizers=True)
    return result.get_depth()


def run_opt_exp(wdir: str = "./output/graph_14/"): # change working directory up to you

    # edges = [[0,7], [1,7], [2,7], [3,7], [4,7], [6,7], [5,6]]
    edges = [[0,7],[5,6],[1,7],[2,7],[3,7],[4,7],[6,7]]
    depth = graph_state_lassynth(edges, index=1, wdir=wdir)
    print(f"Optimized depth for graph 14: {depth}")


if __name__ == "__main__":
    run_opt_exp()
