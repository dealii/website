Linux
=====

## Ubuntu 24.04 and 26.04

Install deal.II 9.8.0 from the
[backports](https://launchpad.net/~ginggs/+archive/ubuntu/deal.ii-9.8.0-backports):

```sh
sudo add-apt-repository ppa:ginggs/deal.ii-9.8.0-backports
sudo apt update
sudo apt install libdeal.ii-dev libdeal.ii-doc build-essential cmake
```

The download is about 1.3 GB and takes 5.6 GB on disk.
Then [run a tutorial program](#run-a-tutorial-program).

## Debian 13

Debian 13 contains deal.II 9.6.2. For a newer release, see
[below](#newer-versions).

```sh
sudo apt update
sudo apt install libdeal.ii-dev libdeal.ii-doc build-essential cmake
```

Then [run a tutorial program](#run-a-tutorial-program).

## Run a tutorial program

On Ubuntu and Debian, the tutorial programs are in
`/usr/share/doc/libdeal.ii-doc/examples`. Copy the first one, compile it, and
run it:

```sh
cp -r /usr/share/doc/libdeal.ii-doc/examples/step-1 .
cd step-1
cmake .
make run
```

The program writes two meshes, `grid-1.svg` and `grid-2.svg`. The
[tutorial](/current/doxygen/deal.II/step_1.html) explains how it works.

## Newer versions

To use a newer release or the development version, install the package as above
and then [compile deal.II yourself](source.md). The package also installs the
libraries that deal.II depends on.

## Other distributions

| Distribution | Package |
|---|---|
| Arch Linux | [`deal-ii`](https://aur.archlinux.org/packages/deal-ii) in the AUR |
| FreeBSD | [`math/deal.ii`](https://www.freshports.org/math/deal.ii) |
| Gentoo | [`sci-libs/dealii`](https://packages.gentoo.org/packages/sci-libs/dealii) |

If there is no package for your system, use [candi or Spack](clusters.md).
