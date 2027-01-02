Visualization
=============

How to read the graphical output of deal.II. For curved cells and higher order
elements, see the [notes on high-order
output](https://github.com/dealii/dealii/wiki/Notes-on-visualizing-high-order-output).

## The graphical output files don't make sense to me -- they seem to have too many degrees of freedom!

Let's assume you have a 2x2 mesh and a Q<sub>1</sub> element then you would
assume that output files (e.g. in VTK format) just have 9 vertex locations
and 9 values, one for each of the 9 nodes of the mesh. However, the file
actually shows 16 vertices and 16 such values.

The reason is that frequently output quantities in deal.II are discontinuous: it
may be that the finite element in use is discontinuous to begin with; or that
the quantity we want to output is defined on a cell-by-cell basis (e.g. error
indicators) and therefore discontinuous; or that it is a quantity computed from
a DataPostprocessor object that could be discontinuous. In order to not make
things more complicated than necessary, deal.II always assumes that quantities
are discontinuous, even if some of them may in fact be continuous. But graphical
formats want to see one value for each output field per vertex. The solution is
to simply output each vertex multiple times -- with different vertex numbers but
at exactly the same location, once for each cell it is adjacent to. The 2x2 mesh
in the example therefore has 16 vertices (4 vertices for each of the 4 cells)
and we output 16 values. Several of these vertices will have the same location
and if the field is indeed continuous, several of the values will also be the
same.

## My solution appears discontinuous at hanging nodes

If you are using higher order elements or a manifold that describes
curved geometries, then the solution only looks discontinuous but isn't
really -- it's just that we can't describe exactly to visualization
programs what deal.II is doing internally.

Let's consider the "higher order element" case first.
What's happening is that the solution is, in fact, a higher
order polynomial (e.g., a quadratic polynomial) along each edge of a
cell but because most visualization file formats only support writing
data as bilinear elements we need to write data in a way that shows
only a linear interpolation of this higher order polynomial along each
edge. This is no problem if the two neighboring elements share the
entire edge because then the linear interpolations from both sides
coincide. However, if we have a hanging node, then the value at the
hanging node appears to float above or below the linear interpolation
from the longer side, like here (in the left picture, see the gap at
the bottom in the blue green area, and around the top left in the
greenish area; pictures by Kevin Dugan):

<img width="400px" src="/images/wiki/gap-in-q2-1.png" align="center" />
<img width="400px" src="/images/wiki/gap-in-q2-2.png" align="center" />

The solution is in fact continuous: even though we only show a
linear interpolation on the long edge, the true solution actually goes
through the "floating" node.

To lessen the problem, call `DataOut::build_patches()` with an argument larger
than one. This outputs the solution as a linear interpolation on a larger number
of "patches" per cell (e.g., 5x5 patches per cell). For the VTK and VTU formats,
you can output the solution as a higher-order polynomial instead: also set
`DataOutBase::VtkFlags::write_higher_order_cells`, and the argument becomes the
polynomial degree.

There is a related problem if you have a mesh that has a manifold attached to
cells and edges that leads to non-straight edges, such as the annular mesh in
step-1 and step-2 (take a close look at the second ring of edges from the
outside):

<img width="400px" src="/images/wiki/gap-in-mesh.png" align="center" />

Here, internally, the edges are all curved and describe circle segments,
but the output visualizes them as straight edges, so the two small edges do not
seem to cover the one large edge at a hanging node.

If you are in fact using a Q1 element and you see gaps in the solution as in the
first set of pictures above, then there is a bug in your code. One
possibility is that you forget to call `AffineConstraints::distribute()`
after solving the linear system, or you do not set up these
constraints correctly to begin with.

## How to plot the error as a pointwise function

The functions that [compute the error](equations.md#how-do-i-compute-the-error)
return one value per cell, which depends on the size of the cell. To visualize
the pointwise error instead, for example because you want to find a pattern in
why the solution is not as you expect it to be, do this:

-   Interpolate the exact solution
-   Subtract the computed solution from the interpolated exact solution
-   Put the resulting vector into a
    [DataOut object](/current/doxygen/deal.II/classDataOut.html).
    This will plot the nodal values of the errors u-u<sub>h</sub> on the current
    mesh.

As an example, the following code shows how to do this in principle:

``` cpp
  template <int dim>
  class ExactSolution : public Function<dim>
  {
  public:
    ExactSolution () : Function<dim>(dim+1) {}

    virtual double value (const Point<dim>   &p,
                          const unsigned int  component) const override
    {
      return ...exact solution as a function of p...
    }
  };

  template <int dim>
  void MyProblem<dim>::plot_error () const
  {
    Vector<double> interpolated_exact_solution (dof_handler.n_dofs());
    VectorTools::interpolate (dof_handler,
                              ExactSolution<dim>(),
                              interpolated_exact_solution);
    interpolated_exact_solution -= solution;

    DataOut<dim> data_out;

    data_out.attach_dof_handler (dof_handler);
    data_out.add_data_vector (solution, "solution");
    data_out.add_data_vector (interpolated_exact_solution, "pointwise_error");
    data_out.build_patches ();

    std::ofstream output ("error.vtu");
    data_out.write_vtu (output);
  }
```

## I'm trying to plot the right hand side vector but it doesn't seem to make sense!

In particular, what you probably see is that the plot shows values that are
smaller by a factor of two along the boundary than in the inside, and by a
factor of four in the corners (in 2d) or eight (in 3d). Similarly, on
adaptively refined cells, the values appear to scale with the cell size.
The reason is that trying to plot a right hand side vector doesn't make
sense.

While you plot the vector as if it is a function (by connecting dots with
straight lines in 1d, or plotting surfaces in 2d), your right hand
side vector is in fact an element of the dual space.

-   A vector in primal space is a vector of nodal values so that
    `sum_i U_i phi_i(x)` is a reasonable function of `x`. Solution vectors are
    examples of elements of primal space.
-   A vector in dual space is a vector W formed from the integration of an
    object in primal space against the shape functions, e.g.
    `W_i = int f(x) phi_i(x)`. Examples of dual vectors are right hand side
    vectors.

For vectors in dual space, it doesn't make sense to plot them as functions of
the form `sum_i W_i phi_i(x)`. The reason is that each `W_i` contains the
integral over the support of the shape function `phi_i`, so it depends on the
size of the cells and on whether the shape function lies in the interior or at
the boundary. At the boundary, the integration area happens to be half the size
of that for shape functions in the interior.
