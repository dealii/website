About
=======

What is deal.II?
----------------

deal.II — a name that originally meant to indicate that it is the successor to
the Differential Equations Analysis Library — is a C++ program library targeted
at the computational solution of partial differential equations using adaptive
finite elements. It offers an interface to the complex data structures and
algorithms required.

The main aim of deal.II is to enable rapid development of modern finite element
codes, using among other aspects adaptive meshes and a wide array of tool
classes often used in finite element programs. Writing such programs is a
non-trivial task, and successful programs tend to become very large and complex.
We believe that this is best done using a program library that takes care of the
details of grid handling and refinement, handling of degrees of freedom, input
of meshes and output of results in graphics formats, and the like. Likewise,
support for several space dimensions at once is included in a way such that
programs can be written independent of the space dimension without unreasonable
penalties on run-time and memory consumption.

deal.II is [widely used](../community/publications.md) in many academic and
commercial projects. For its creation, its principal authors have received the
2007 J. H. Wilkinson Prize for Numerical Software as well as the 2025 SIAM/ACM
Prize in Computational Science and Engineering. It is also part of the industry
standard SPEC CPU 2006 and SPEC CPU 2017 benchmark suites used to determine the
speed of computers and compilers.

deal.II originally emerged in the 1990s from work at the Numerical Methods Group
at Universität Heidelberg, Germany, which was then at the forefront of adaptive
finite element methods and error estimators. It is now a global, open source
project maintained by a geographically diverse set of developers, and has more
than 400 [contributors](../community/team.md). Over the years, development of
deal.II has been [funded](funding.md) by grants from the National Science
Foundation, the Deutsche Forschungsgemeinschaft, and a large number of other
funding agencies from around the world.

What deal.II can offer you
--------------------------

Among other features, deal.II offers:

- Support for one, two, and three space dimensions, using a unified interface
  that allows you to write programs that are almost dimension independent.

- Handling of locally refined grids, including different adaptive refinement
  strategies based on local error indicators and error estimators. h, p, and hp
  refinement are fully supported for continuous and discontinuous elements.

- Meshes of quadrilaterals and hexahedra, and of [triangles, tetrahedra, wedges,
  and pyramids](/current/doxygen/deal.II/group__simplex.html).

- Support for a variety of finite elements: Lagrange elements of any order,
  continuous and discontinuous; Nedelec and Raviart-Thomas elements of any
  order; elements composed of other elements.

- Parallelization on a single machine through Taskflow and across nodes via MPI.
  deal.II has been shown to scale to more than 300,000 cores.

- [Matrix-free](/current/doxygen/deal.II/step_37.html) methods, [geometric
  multigrid](/current/doxygen/deal.II/step_16.html), and support for
  [GPUs](/current/doxygen/deal.II/step_64.html) through Kokkos.

- Extensive documentation: [tutorial
  programs](/current/doxygen/deal.II/Tutorial.html) and thousands of pages of
  programming interface documentation with explanations of all classes,
  functions, and variables.

- Modern software techniques that make access to the complex data structures and
  algorithms as transparent as possible. The use of object oriented programming
  allows for program structures similar to the structures in mathematical
  analysis.

- A complete stand-alone linear algebra library including sparse matrices,
  vectors, Krylov subspace solvers, support for blocked systems, and interfaces
  to other packages such as Trilinos, PETSc and METIS.

- Support for several output formats, including VTU and HDF5/XDMF for
  visualization.

- Free source code under an [Open Source license](logo.md#license), and the
  invitation to contribute to further development of the library.
