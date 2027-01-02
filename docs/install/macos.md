macOS
=====

## Package

The package contains deal.II 9.7.1 and its dependencies. It is for Macs with an
ARM processor (M1 or later) that run macOS Sequoia or Tahoe.

1. Install the command line tools:

    ```sh
    xcode-select --install
    ```

2. [Download the package](download.md#macos) for your version of macOS, open it,
   and drag `deal.II.app` to the Applications folder.

3. Open `deal.II.app`. It starts a terminal in which deal.II is set up.

    If macOS blocks the app because it is from an unidentified developer, go to
    System Settings, Privacy & Security, and click Open Anyway.

4. In this terminal, copy the first tutorial program, compile it, and run it:

    ```sh
    cp -r /Applications/deal.II.app/Contents/Resources/Libraries/share/deal.II/examples/step-1 .
    cd step-1
    cmake .
    make run
    ```

## Compile deal.II 9.8.0

There is no package for deal.II 9.8.0. [candi](https://github.com/dealii/candi)
compiles it together with its dependencies. Support for macOS is experimental,
and some optional libraries do not work.

1. Install the command line tools as above, and [Homebrew](https://brew.sh/).
   Then install CMake and MPI:

    ```sh
    brew install cmake open-mpi
    ```

2. Run candi, here with a small set of optional libraries:

    ```sh
    git clone https://github.com/dealii/candi.git
    cd candi
    ./candi.sh -j 4 --packages="hdf5 p4est trilinos dealii"
    ```

On a Mac with an Intel processor, use GCC. When candi starts, it prints the
commands.
