from lassynth.lattice_surgery_synthesis import LatticeSurgerySynthesizer
import time
# from lassynth import LatticeSurgerySynthesizer


# KISSAT_DIR = "/usr/local/bin/"  # change this to yours
KISSAT_DIR = "/mnt/d/Cambridge/course/uqa/paper_project/code/kissat/build"

SPECS = {
    "factory_121": {
        "max_i":5,
        "max_j":5,
        "max_k":12,
        "ports":[
            {"location":[0,0,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[2,0,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[4,0,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[0,2,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[0,4,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[0,1,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[2,2,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[1,1,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[3,3,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[4,4,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[1,3,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[3,1,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[2,4,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[4,2,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[4,3,0],"direction":"+K","z_basis_direction":"I"},
            {"location":[4,1,12],"direction":"-K","z_basis_direction":"I"}
        ],
        "stabilizers":[
            "X...XXX.X..X.XX.",
            ".X..XX.XX.X.X.X.",
            "..X.X.XXXX..XX..",
            "...X.XXXXXXX....",
            "ZZZ.Z...........",
            "ZZ.Z.Z..........",
            "Z.ZZ..Z.........",
            ".ZZZ...Z........",
            "ZZZZ....Z......Z",
            "..ZZ.....Z.....Z",
            ".Z.Z......Z....Z",
            "Z..Z.......Z...Z",
            ".ZZ.........Z..Z",
            "Z.Z..........Z.Z",
            "ZZ............ZZ",
            "........XXXXXXXX"
        ]
    }
}