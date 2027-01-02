General questions
=================

## Can I use triangles/tetrahedra in deal.II?

Yes, you can! Since release 9.3, we provide simplex and mixed mesh support. To
get started, see the [Simplex](/current/doxygen/deal.II/group__simplex.html)
module page, which contains two small example programs.

The implementation of triangles and tetrahedra (collectively named simplices)
covers the most common use-cases, i.e.,

1.  low-order Lagrange elements (via `FE_SimplexP`)
2.  elements suitable for mass lumping (via `FE_SimplexP_Bubbles`)
3.  support for parallel calculations (via `parallel::shared::Triangulation` and
    `parallel::fullydistributed::Triangulation`).

Current limitations include

1.  No mesh adaptivity in 3d.
2.  Some library functions (such as `GridGenerator::extract_boundary_mesh()`) do
    not yet work with simplices. If you call these functions with simplex meshes
    then they will throw exceptions.

deal.II also supports mixed meshes, i.e., meshes (in 2d) containing both
triangles and quadrilaterals or (in 3d) tetrahedra, hexahedra, pyramids, and
wedges.

The deal.II developers are continuing to work on closing the gaps between the
hypercube and simplex elements. Since we have not yet achieved feature parity
the implementation is marked as 'work in progress', even though the present
implementation has been used for years in active research projects and
publications.

## I want to use deal.II in my company. Do I need a special license?

No. We encourage commercial use of deal.II, and you can use it in your company
under its open source license, the [Apache License 2.0 with LLVM
Exception](https://github.com/dealii/dealii/blob/master/LICENSE.md). In
particular:

-   If you *develop a code based on deal.II*, you can keep it closed source,
    under a proprietary license.
-   You don't need to publish *changes you make to deal.II itself*. You will
    probably be interested to get them into the upstream development sources
    anyway (e.g., in cases of bugs) rather than having to forward port them
    indefinitely. Of course, we are interested in this as well.

We moved to the Apache license to better accommodate commercial use. For
backward compatibility, and because a few parts have not been moved yet, deal.II
remains dual licensed under the LGPL.

The libraries that deal.II uses have their own licenses. None of this is legal
advice and it does not override the provisions of the licenses; please read them
carefully.

## How do I get the degree of freedom indices at vertices?

For simple cases (for example, where only `FE_Q` elements are used) you could
use the `cell->vertex_dof_index()` function. This would mean that you'd require
a single grid traversal to extract each DoF value associated with support
points corresponding to the vertices. The code to do this would look something
like this:

``` cpp
auto cell = dof_handler.begin_active ();
const auto endc = dof_handler.end ();
for (; cell != endc; ++cell)
{
  for (unsigned int vertex = 0; vertex < GeometryInfo<dim>::vertices_per_cell;
       ++vertex)
  {
    for (unsigned int component=0; component<fe.n_components(); ++component)
      // Index associated with the given component at the cell local vertex
      const unsigned int idx = cell->vertex_dof_index(vertex,component);
  }
}
```

If this is something that you might repeat often then you could use the
`GridTools::find_cells_adjacent_to_vertex()` function to cache this association
once up front for a single vertex, or the `GridTools::vertex_to_cell_map()`
function to do the same for all vertices.

For the most general case (e.g., when using non-primitive finite elements), you
might need to use `DoFTools::map_dofs_to_support_points()` function and then
find which support points at located at the vertex position that you're
interested in.

## I am using discontinuous Lagrange elements (`FE_DGQ`) but they don't seem to have vertex degrees of freedom!?

Indeed. And here's the reason: a vertex is an entity that is shared between
different cells, i.e. it doesn't belong to one cell or another. If you have
a shape function that is associated with it, then its support will extend
to all of the cells that are adjacent to the vertex since no cell is
different than any other cell. This is what happens, for example, with the
`FE_Q(1)` element. The same is true, by the way, for degrees of freedom
(and associated shape functions) that correspond to edges and faces between
cells.

But that doesn't answer the question of discontinuous elements. There, you
have functions that are interpolation polynomials whose <i>support
point</i> happens to be located at the same position as the vertex, but the
actual support of the shape function is restricted to a single cell. In
other words, *logically* these shape functions belong to a cell, not a
vertex or edge or face, since the latter are all shared between adjacent
cells. What this leads to is that, for example for the `FE_DGQ(1)` element,
you have

-   `fe.dofs_per_vertex` is zero
-   `fe.dofs_per_line` is zero
-   `fe.dofs_per_face` is zero
-   `fe.dofs_per_cell` is 4 in 2d and 8 in 3d.
    In other words, all shape functions are associated with the cell interior.

## How do I access values of discontinuous elements at vertices?

The previous question answered why DG elements aren't defined at the
vertices of the mesh. Consequently, functions like `cell->vertex_dof_index`
aren't going to provide anything useful. Nevertheless, there are occasions
where one would like to recover values of a discontinuous field at the
location of the vertices, for example to average the values one gets from
all adjacent cells in recovery estimators.

So how does one do that? The answer is: Getting the values at the vertices
of a cell works just like getting the values at any other point of a cell.
You have to set up a quadrature formula that has quadrature points at the
vertices and then use an FEValues object with it. If you then use
`FEValues::get_function_values()`, you will get the values at all quadrature
points (i.e. vertices) at once.

Setting up this quadrature formula can be done in two different ways: (i)
You can create an object of type `Quadrature` from a vector of points that
you can initialize with the reference coordinates of the 2<sup>dim</sup>
vertices of a cell; or (ii) you can use the `QTrapezoid` class that has its
quadrature points in the vertices. In the latter case, however, you need to
verify that the order of quadrature points is indeed the same order as the
vertices of a cell and, if that is not the case, translate between the two
numbering systems.

## When I run the tutorial programs, I get slightly different results

This is sometimes unavoidable. deal.II uses a number of iterative
algorithms (e.g. in solving linear systems, but the adaptive mesh
refinement loop is also an iteration if you think about it) where certain
criteria are specified by comparing floating point numbers. For example,
the CG method terminates the iteration whenever the residual drops below a
certain threshold; similarly, we refine as many cells as are necessary to
take care of a fraction of the total error. In both cases, the quantities
that are compared are floating point numbers which are subject to floating
point round off. The problem is that floating point round off depends on
the processor (sometimes), compiler flags or randomness (if parallelization
is involved) and consequently a solver may terminate one iteration
earlier or later, depending on your environment, than the one from which we
produced our results. With a different solution typically come different
refinement indicators and different meshes downstream.

In other words, this is something that simply happens. What should worry
you, however, is if you run the same program twice and you get slightly
different output. This hints at non-deterministic effects that one should
investigate.

## How to get the (mapped) position of support points of my element?

Option 1: The support points on the unit cell can be accessed using
`FiniteElement::get_unit_support_points()` and mapped to real coordinates
using `Mapping::transform_unit_to_real_cell()`

Option 2: `DoFTools::map_dofs_to_support_points()` maps all the support
points at once.

Option 3: You can create a FEValues object using the support points as a
Quadrature:

``` cpp
Quadrature<dim> q(fe.get_unit_support_points());
FEValues<dim> fe_values (..., q, update_quadrature_points);
...
fe_values.get_quadrature_points();
```

## What does XXX mean?

If you encounter a term you are not familiar with, take a look at the [deal.II
glossary](/current/doxygen/deal.II/DEALGlossary.html).

## I'm fluent in deal.II, are there jobs for me?

Certainly. People with numerical skills are a sought commodity, both in
academia and in businesses. In the US, the National Labs are also hiring
lots of people in this field.
