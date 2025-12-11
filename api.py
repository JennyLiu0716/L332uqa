import time
import json
from port import generate_ports
from itertools import combinations, permutations, product
from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesizer
KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"

max_i = 2
max_j = 2
max_k = 3
possible_ports = generate_ports(max_i, max_j, max_k)
num_ports = 4
input_dict = {
  "max_i": max_i, "max_j": max_j, "max_k": max_k
}
input_dict["stabilizers"] = ["Z.Z.", ".ZZZ", "X.XX", ".X.X"]


def possible_z_basis(direction):
    base = direction.replace('-', '').replace('+', '')
    if base == 'J':
        # return ['I', 'K']
        return ['K']
    elif base == 'I':
        # return ['J', 'K']
        return ['K']
    # return ['I', 'J']
    return ['J']


def parse_lasre(path):
    with open(path) as f:
        return json.load(f)
    
def expand_z_basis_for_perm(perm):
    # Collect possible z-basis options for each element
    options = [possible_z_basis(elem['direction']) for elem in perm]
    # Cartesian product of all options
    for combo in product(*options):
        new_perm = []
        for elem, z in zip(perm, combo):
            new_elem = elem.copy()
            new_elem['z_basis_direction'] = z
            new_perm.append(new_elem)
        yield new_perm

def parse_dimacs_header(path):
    with open(path) as f:
        for line in f:
            if line.startswith("p cnf"):
                _, _, vars_, clauses_ = line.split()
                return int(vars_), int(clauses_)
    return None, None

results = []
break_flag = False
count = 0
for combo in combinations(possible_ports, num_ports):
    # for perm in permutations(combo):
        for assigned_perm in expand_z_basis_for_perm(combo):
            count +=1
            print(count)
            # action(assigned_perm)   
            input_dict["ports"] = assigned_perm
            las_synth = LatticeSurgerySynthesizer(solver="kissat", kissat_dir=KISSAT_DIR)
            start = time.time()
            result = las_synth.solve(
                specification=input_dict,
                dimacs_file_name="exoutput/cnot_port/dimacs/" + str(count), # uncomment to save files
                sat_log_file_name="exoutput/cnot_port/sat_log/" + str(count),
                print_detail=False
            )
            solve_time = time.time() - start
            if result is None:
                vars_, clauses_ = parse_dimacs_header("exoutput/cnot_port/dimacs/" + str(count) + ".dimacs")
                results.append({
                    "id": count,
                    "ports": assigned_perm,
                    "solve_success": False,
                    "solve_time": solve_time,
                    "vars": vars_,
                    "clauses": clauses_,
                })            
                continue
            result = result.after_default_optimizations()
            result.save_lasre("exoutput/cnot_port/kis_lasre/"+str(count)+".json")
            result.to_3d_model_gltf("exoutput/cnot_port/kis_gltf/"+str(count)+".gltf", attach_axes=True)
            result.verify_stabilizers_stimzx(specification=input_dict, print_stabilizers=True)
            
            lasre_data = parse_lasre("exoutput/cnot_port/kis_lasre/"+str(count)+".json")
            vars_, clauses_ = parse_dimacs_header("exoutput/cnot_port/dimacs/" + str(count) + ".dimacs")
            results.append({
                "id": count,
                "ports": assigned_perm,
                "solve_success": True,
                "solve_time": solve_time,
                "vars": vars_,
                "clauses": clauses_,
                "n_i": lasre_data["n_i"],
                "n_j": lasre_data["n_j"],
                "n_k": lasre_data["n_k"],
                "n_s": lasre_data["n_s"],
            })
    #         if count >= 20:
    #             break_flag = True
    #             break
    #     if break_flag:
    #         break
    # if break_flag:
    #     break


# print(input_dict)
print("Total configurations:", count)
with open("exoutput/cnot_port/port_results.json", "w") as f:
    json.dump(results, f, indent=2)

