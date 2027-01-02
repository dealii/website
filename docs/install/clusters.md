# Clusters: candi and Spack

candi and Spack compile deal.II together with the libraries it depends on.
Neither needs administrator rights.

## candi

[candi](https://github.com/dealii/candi) is a shell script maintained by the
deal.II community. By default, it installs the latest deal.II release with HDF5,
OpenCASCADE, p4est, ParMETIS, PETSc, SLEPc, SUNDIALS, SymEngine, and Trilinos.

1. Load the modules for a compiler, MPI, CMake, and BLAS/LAPACK. Their names
   depend on the cluster; `module avail` lists them.

2. Download candi and start it. `-j` sets the number of parallel compile jobs,
   `-p` the installation directory:

    ```sh
    git clone https://github.com/dealii/candi.git
    cd candi
    ./candi.sh -j 8 -p $HOME/dealii-candi \
      --platform=deal.II-toolchain/platforms/supported/linux_cluster.platform
    ```

    On your own computer, leave out `--platform`. candi then detects the system
    and prints the packages you have to install first.

3. Set the environment variables. Do this in every new shell, after loading the
   same modules, or add the line to `~/.bashrc`:

    ```sh
    source $HOME/dealii-candi/configuration/enable.sh
    ```

To choose other libraries, another deal.II version, 64-bit indices, or MKL, edit
`candi.cfg` before you start candi. The
[README](https://github.com/dealii/candi#readme) describes all options.

## Spack

[Spack](https://spack.io/) is a package manager for supercomputers:

```sh
git clone --depth=2 https://github.com/spack/spack.git
. spack/share/spack/setup-env.sh
spack install dealii
spack load dealii
```

`spack load` also sets `DEAL_II_DIR`. To use the MPI library of the cluster,
load its module and run `spack external find` before you install deal.II. See
[Getting Started](https://spack.readthedocs.io/en/latest/getting_started.html)
and [external
packages](https://spack.readthedocs.io/en/latest/packages_yaml.html) in the
Spack documentation.
