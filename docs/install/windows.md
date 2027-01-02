Windows
=======

Use the Windows Subsystem for Linux (WSL). It runs Ubuntu inside Windows, and
deal.II works there as it does on Linux.

1. Open PowerShell as administrator, and install Ubuntu:

    ```powershell
    wsl --install -d Ubuntu-24.04
    ```

2. Restart the computer, open Ubuntu from the Start menu, and create an account
   when asked.

3. In the Ubuntu terminal, follow the [instructions for
   Ubuntu](linux.md#ubuntu-2404-and-2604).

To edit your programs, you can use [VS Code](https://code.visualstudio.com/)
with the extensions "WSL" and "C/C++".

See Microsoft's [WSL
guide](https://learn.microsoft.com/en-us/windows/wsl/install) if the
installation fails.

!!! note "Without WSL"

    deal.II can be compiled with Visual Studio, but most optional libraries,
    such as MPI, PETSc, and Trilinos, are not available. Cygwin and MinGW do not
    work.
