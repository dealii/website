Installing from source
======================

Compile deal.II yourself if you need a newer version than your package, other
compiler flags or optional libraries, or if you want to change deal.II itself.

## 1. Install the dependencies

The easiest way is to install the deal.II package of your distribution, **even
if it is an older version**. It also installs the libraries you need to compile
a newer one. On Ubuntu and Debian:

```sh
sudo apt install libdeal.ii-dev build-essential cmake
```

Without administrator rights, or if the libraries are too old, use
[candi or Spack](clusters.md).

## 2. Get the source code

[Download](download.md) and unpack the release, or clone the development
version:

```sh
git clone https://github.com/dealii/dealii.git
```

To submit your changes, see [How to
participate](../community/participate.md#your-first-patch).

## 3. Configure and compile

Replace `dealii-X.Y.Z` with the directory of the source code:

```sh
mkdir build
cd build
cmake -DCMAKE_INSTALL_PREFIX=/path/to/install/dir ../dealii-X.Y.Z
make -j4 install
make test
```

Compiling takes between a few minutes and an hour. If the compiler stops with an
internal error or a segmentation fault, it has probably run out of memory: use a
smaller number after `-j`.

The [installation instructions](/current/readme.html) list the requirements, the
optional libraries, and all configuration options of the current release. There
are separate [instructions for the development version](/developer/readme.html).

## 4. Use your version

If you also installed a package, there are now two versions of deal.II on your
computer. Tell CMake which one your program should use:

```sh
cmake -DDEAL_II_DIR=/path/to/install/dir .
```

## GPU support

deal.II supports running computations on GPUs. There are two different
approaches that are supported for solving linear systems on devices:

1.  Using existing linear algebra libraries and solvers for assembled matrices
    (using PETSc/HYPRE or Trilinos)
2.  Using the deal.II Portable Matrix-free framework (using Kokkos)

Here, we only discuss the matrix-free approach as used in
[step-64](/current/doxygen/deal.II/step_64.html) and
[step-104](/current/doxygen/deal.II/step_104.html).

### Portable Matrix-free support

The Portable Matrix-free support allows for the use of GPU-accelerated
matrix-free solvers. It is built using the Kokkos library for performance
portability. As such, it can be run on a CPU (slow, for debugging purposes) and
on modern GPUs from all major vendors (NVIDIA, AMD, Intel).

To enable GPU support, Kokkos 4.0 or newer needs to be configured with one of
the GPU backends enabled. For this, Kokkos needs to be configured as an external
library. For a normal deal.II build, we bundle a version of Kokkos, but this
only supports the serial backend (running on CPUs).

You can either configure Kokkos separately or within a build of Trilinos. The
easiest way to achieve this is to use [candi](https://github.com/dealii/candi)
and to enable CUDA, HIP, or SYCL support and the `kokkos` package in
`candi.cfg`.

#### Manual Kokkos configuration

If you do not want to use candi, a manual CUDA configuration of Kokkos (this is
also what candi does) would look like this:

    cmake -D BUILD_SHARED_LIBS=ON \
          -D Kokkos_ENABLE_CUDA=ON \
          -D Kokkos_ENABLE_CUDA_LAMBDA=ON \
          -D Kokkos_ENABLE_CUDA_CONSTEXPR=ON \
          ..

For HIP or SYCL, enable `Kokkos_ENABLE_HIP` or `Kokkos_ENABLE_SYCL` instead, and
use the compiler listed below.

With a working Kokkos installation, deal.II with external Kokkos can be
configured using

          -D DEAL_II_WITH_KOKKOS=ON \
          -D KOKKOS_DIR=${KOKKOS_DIR} \
          -D DEAL_II_MPI_WITH_DEVICE_SUPPORT=OFF

where you can turn on MPI device support if your MPI installation is "device
aware". This is typically available on supercomputers but not on a standard
workstation. Enabling device aware MPI significantly improves performance on
computations with more than one GPU.

Finally, you also need to specify the correct compiler wrapper for deal.II to
use. For CUDA this is the following, unless you compile with Clang, which can be
used directly:

          -D CMAKE_CXX_COMPILER=${KOKKOS_DIR}/bin/nvcc_wrapper

For HIP you should use `-D CMAKE_CXX_COMPILER=hipcc`, and for SYCL
`-D CMAKE_CXX_COMPILER=icpx`.
