Docker and virtual machine
==========================

## Docker

The images on [Docker Hub](https://hub.docker.com/r/dealii/dealii/) contain
deal.II and almost all optional libraries. The following command starts a
container with the development version in the directory you are in:

```sh
docker run --rm -t -i -v `pwd`:/home/dealii/app dealii/dealii:master-noble
```

See the [list of tags](https://hub.docker.com/r/dealii/dealii/tags) for other
versions and [docker-files](https://github.com/dealii/docker-files) for how the
images are built. They also work in continuous integration services such as
GitHub Actions and GitLab CI.

## Virtual machine

The [deal.II + ASPECT virtual
machine](http://www.math.clemson.edu/~heister/dealvm/) is a VirtualBox image for
Windows, macOS, and Linux with deal.II 9.7.0 and the mantle convection code
[ASPECT](https://aspect.geodynamics.org/) installed. The download is 7.8 GB. The
image needs an x86 processor and does not run on Macs with Apple silicon (M1 or
newer).
