Solving your equation
=====================

How to get from your equation to a program, and how to measure the error of the
solution.

## Can I solve my particular problem?

If you can write it as a partial differential equation, most likely yes. deal.II
provides meshes, finite elements, linear algebra, and solvers, but it is not a
ready-made simulation program: you write the code that assembles and solves your
equation. The [tutorial](/current/doxygen/deal.II/Tutorial.html) shows how, for
example for elasticity, flow, and wave problems.

The [gallery](../community/gallery.md) and the
[publications](../community/publications.md) show what others have solved with
deal.II. If you are not sure, describe your problem in the [discussion
group](https://groups.google.com/d/forum/dealii).

## Where do I start with a new equation?

The deal.II tutorial has a number of programs that deal with particular
kinds of equations, such as vector-valued problems, mixed discretizations,
nonlinear and time-dependent problems, etc. The best way to start is to
take a look at the existing tutorial programs and see if there is one that
is already close to what you want to do. Then take that, try to understand
its structure, and find a way to modify it to solve your problem as well.
Most applications written based on deal.II are not written entirely from
scratch, but have started out as modified tutorial programs.

## Can I solve problems over complex numbers?

Yes, you can, and it has been done numerous times with deal.II. However, we
have a standard recommendation: consider such problems as systems of
partial differential equations, where the individual components of the
solution are the real and imaginary part of your unknown. The reason for
this is that for complex-valued problems, the product `<u,v>` of two vectors
is not the same as `<v,u>`, and it is very easy to get this wrong in many
places. If you want to avoid these common traps, then the easiest way
around is to split up your equation into two equations of real and imaginary
part first, and then treat the resulting system as a system of real
variables. This also makes the type of linear system clearer that you get
after discretization, and tells you something about which solver may be
adequate for it.

The step-29 tutorial program shows how this is done for a complex-valued
Helmholtz problem.

On the other hand, you can also work directly with complex numbers. step-58 does
this, for example, but to avoid the issue with iterative solvers that may not be
correct when computing inner products and perhaps products with the
transpose/Hermitian of the matrix, it uses a direct solver.

## How can I solve a system of PDEs instead of a single equation?

The easiest way to do this is setting up a system finite element after you
chose your base element, e.g.,

``` cpp
FE_Q<dim> base_element(2);
FESystem<dim> system_element(base_element, 3);
```

will produce a biquadratic element for a system of 3 equations. With this
finite element, all the functions that you always called for a scalar
finite element should just work for this vector-valued element as well.

Refer to the step-8 and in particular to the step-20 tutorial programs for a lot
more information on this topic. Several of the other tutorial programs beyond
step-20 also use vector-valued elements and there is a whole
[module](/current/doxygen/deal.II/group__vector__valued.html) in the
documentation on vector-valued problems that is worth reading.

## Is it possible to use different models/equations on different parts of the domain?

Yes. The step-46 tutorial program shows how to do this: It solves a problem
in which we solve Stokes flow in one part of the domain, and elasticity in
the rest of the domain, and couple them on the interface. Similar
techniques can be used if you want to exclude part of the domain from
consideration, for example when considering voids in a body in which the
governing equations do not make sense because there is no medium.

## Can I solve problems with higher regularity requirements?

On meshes with rectangular cells, you can use the
[`FE_Hermite`](/current/doxygen/deal.II/classFE__Hermite.html) elements, which
are *C<sup>1</sup>* or smoother. For general meshes, we recommend solving these
problems by converting a higher-order problem into a lower-order one; e.g., one
can rewrite a biharmonic problem as a coupled pair of Laplace equations.

Some projects have managed to use deal.II for problems with higher regularity
requirements by exploiting properties of structured grids: see
<https://arxiv.org/abs/1810.02473> for more information.

## How do I compute the error?

If your goal is to compute the error in the form ‖u-u<sub>h</sub>‖ in some kind
of norm, then you should use the function
[`VectorTools::integrate_difference()`](/current/doxygen/deal.II/namespaceVectorTools.html)
which can compute the norm above in any number of norms (such as the L2, H1,
etc., norms). Take a look at step-7.

On the other hand, if your goal is to *estimate* the error, then the one class
that can do this is
[`KellyErrorEstimator`](/current/doxygen/deal.II/classKellyErrorEstimator.html).
This class is used in most of the tutorial programs that use adaptively refined
meshes, starting with step-6.

## How do I create the mesh for my problem?

Before answering the immediate question, one remark: When you use adaptive
mesh refinement, you definitely want the initial mesh to be as coarse as
possible. The reason is that you can make it as fine as you want using
adaptive refinement as long as you have memory and CPU time available.
However, this requires that you don't waste mesh cells in parts of the
domain where they don't pay off. As a consequence, you don't want to start
with a mesh that is too fine to start with, because that takes up a good
part of your cell budget already, and because you can't coarsen away cells
that are in the initial mesh.

That said, there are essentially three ways to generate a mesh, all of
which are discussed in significantly more detail in the step-49 tutorial
program:

-   For many standard geometries (square, cube, circle, sphere, ...) there
    are functions in namespace `GridGenerator` that can generate coarse
    meshes.
-   If `GridGenerator` does not offer a mesh for the geometry you have, but
    if the geometry is simple, then you can often create one "by hand". Take
    a look, for example, at how we create the mesh in step-14 using the
    `Triangulation::create_triangulation` function. All you need to do is
    take a piece of paper, draw the geometry and a number of coarse cells
    that form quadrilaterals, identify the locations of vertices and the
    connectivity from cells to vertices, and pass the corresponding lists to
    the Triangulation. Something similar can be done for simple 3d
    geometries.
-   If your geometry is truly complicated enough so that you can't draw a
    mesh by hand any more (i.e. if it requires more than, for example, 20-30
    coarse mesh cells), then you'll need a mesh generator. For
    quadrilaterals and hexahedra, there aren't all that many mesh
    generators. [Gmsh](https://gmsh.info) and [Cubit](https://cubit.sandia.gov/)
    come to mind. The primary problem is that most mesh generators' output
    meshes aren't particularly coarse by default, so you may want to pay
    particular attention to this point when running the mesh generator.
    (This is relevant since deal.II is particularly good about creating
    adaptively refined meshes, but if your coarse mesh is already very large
    then you will likely not have a lot of resources left to adaptively
    refine it some more.) Once you have a mesh from a mesh generator, you
    would read it using the `GridIn` class, which reads files from both Gmsh
    and Cubit, as demonstrated, for example, in step-5.

If all you have is a triangular or tetrahedral mesh, you can
[use it directly](general.md#can-i-use-trianglestetrahedra-in-dealii).

## How do I describe complex boundaries?

Attach a [manifold](/current/doxygen/deal.II/group__manifold.html) to the curved
parts of the mesh. When deal.II refines the mesh, it asks the manifold where to
put the new points, both on the boundary and in the interior. There are classes
for common shapes, such as `SphericalManifold` and `CylindricalManifold`, and
most functions in `GridGenerator` already attach the right ones to the meshes
they create.

The step-53 tutorial program explains how to describe your own geometry, and
step-54 shows how to use CAD geometry.

### How do I ensure that my refined grid is correct when using CAD geometry?

When using CAD geometries, it is critical that the manifold ID's for objects in
the mesh (that is, faces and lines) are correctly set such that, upon
refinement, the child elements are projected to the correct CAD entities. The
mesh that results when this is not done correctly will not only be wrong, but it
may also be difficult to find the source of the error.

The principles that constitute the current best practice are as follows:

1.  Start from the lowest codimension objects, and identify how to deform them.
    For the case of a codimension one triangulation, the cells of a
    `Triangulation<2,3>` are quadrilaterals, that should deform as a
    `TopoDS_Face`. (For a pure 3d triangulation, you might start by setting the
    manifold IDs of the cells themselves.)
2.  For the codimension one case, attach your favourite manifold to the
    `TopoDS_Face` using `cell->set_all_manifold_ids(manifold_id)`. Notice the
    use of `set_all_manifold_ids()`, and **not** `set_manifold_id()`. This is
    necessary because you want all children of these objects to belong to the
    same manifold. In particular, you want all faces that are internal (i.e.,
    that are shared between two objects with the same manifold ID) to inherit
    the same manifold ID. For the choice of manifold to apply here, it is often
    most appropriate to employ a `NormalToMeshProjectionManifold`.
3.  Now go one codimension lower. For this codimension one example, that would
    mean setting the manifold IDs on curves (and for pure 3d meshes, surfaces).
    Follow the same rule as before, setting all manifold IDs on faces that you
    know should follow a known codimension one geometry (for curves, a known
    `TopoDS_Edge`, or `TopoDS_Wire`) using calls to `set_all_manifold_ids()`.
    Here it is often most appropriate to choose
    `ArclengthProjectionLineManifold` objects, attached to the wires that
    identify your geometry.

Doing things in this order guarantees that internal edges get the correct
manifold ID.
