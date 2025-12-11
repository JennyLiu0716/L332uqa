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
        for k in range(max_k):
            ports.append({"location": [0, j, k], "direction": "+I", "z_basis_direction": "U"})
            ports.append({"location": [max_i-1, j, k], "direction": "-I", "z_basis_direction": "U"})
    # left & right
    for i in range(max_i):
        for k in range(max_k):
            ports.append({"location": [i, 0, k], "direction": "+J", "z_basis_direction": "U"})
            ports.append({"location": [i, max_j-1, k], "direction": "-J", "z_basis_direction": "U"})
    return ports

# print(generate_ports(2,2,3))