Debugging
=========

How to avoid, find, and fix bugs in programs that use deal.II.

## Are there strategies to avoid bugs in the first place?

Why yes, good you ask. There are indeed techniques that help you avoid
writing code that has bugs. By and large, these techniques go by the name
<i>defensive programming</i>, and the idea is to get yourself into a
mindset while programming that anticipates that you will make mistakes,
rather than expecting that your code is correct and then reacting to the
situation when it turns out that this isn't true. The point is that even
the most experienced programmers do introduce a lot of bugs into their
code; what makes them good is that they have strategies to find them
quickly and systematically.

Below we show one of the most important lessons learned. A more complete
list can be found in [our code conventions
page](/current/doxygen/deal.II/CodingConventions.html)
which has a collection of best practices including code snippets to show
how they are used.

The single most successful strategy to avoid bugs is to <i>make assumptions
explicit</i>. For example, assume for a second that you have a class that
denotes a point in 3d space:

``` cpp
  class Point3d
  {
  public:
    double coordinate (const unsigned int i) const;
    // ...more here...
  private:
    double coordinates[3];
  };

  double
  Point3d::coordinate (const unsigned int i) const
  {
    return coordinates[i];
  }
```

Here, when we wrote the `coordinate()` function, we worked under the
assumption that the index `i` is between zero and two. As long as that
assumption is satisfied, everything is fine. The problems start when
someone calls this function with an index greater than two -- the function
will in that case simply return garbage, but that may not be immediately
obvious and may only much later lead to weird results in your program.
Inexperienced programmers will say "Why would I do that, it doesn't make
any sense!". Defensive programming starts from the premise that this is
something that simply <i>will happen</i> at one point in time, whether you
want to or not. It's actually not very difficult to do, since all of us
have probably written code like this:

``` cpp
  Point3d point;
  // ... do something with it
  double norm = 0;
  for (unsigned int i=0; i<=3; ++i)
    norm += point.coordinate(i) * point.coordinate(i);
  norm = std::sqrt(norm);
```

Note that we have accidentally used `<=` instead of `<` in the loop.

If we accept that bugs will happen, we should make it as simple as possible
to find them. In the spirit of making assumptions explicit, let's write
above function like this:

``` cpp
  double
  Point3d::coordinate (const unsigned int i) const
  {
    if (i >= 3)
      {
        std::cout << "Error: function called with invalid argument!" << std::endl;
        std::abort ();
      }
    return coordinates[i];
  }
```

This has the advantage that an error message is produced whenever the
function is called with invalid arguments, and for good measure we also
abort the program to make sure the error message can really not be missed
in the rest of the output of the program. The disadvantage is that this
check will always be performed whenever the program runs, even if it is
well tested and we are fairly certain that in all places where the function
is called, indices are valid. To avoid this drawback, the C programming
language has the `assert` macro, which expands to the code above by
default, but that can be disabled using a compiler flag. deal.II provides
an improved version of this macro that is used as follows:

``` cpp
  double
  Point3d::coordinate (const unsigned int i) const
  {
    Assert (i<3, ExcMessage ("Function called with invalid argument!"));
    return coordinates[i];
  }
```

The macro expands to nothing in optimized mode (see below), and if it is
triggered in debug mode it doesn't only abort the program, but also prints
an error message and shows how we got to this point in the program.

Using assertions in your program is the single most efficient way to make
assumptions explicit and help find bugs in your program as early as
possible. If you are looking for some more background, check out the
wikipedia articles on
[assertions](http://en.wikipedia.org/wiki/Assertion_(computing)),
[preconditions](http://en.wikipedia.org/wiki/Precondition) and
[postconditions](http://en.wikipedia.org/wiki/Postcondition), and generally
the [design by contract
methodology](http://en.wikipedia.org/wiki/Design_by_contract).

## How can deal.II help me find bugs?

In addition to using the `Assert` macro introduced above, the deal.II
libraries come in two flavors: debug mode and optimized mode. The
difference is that the debug mode libraries contain a lot of assertions
that verify the validity of parameters you may pass when calling library
functions and classes; the optimized libraries don't contain these and are
compiled with flags that instruct the compiler to optimize. This makes
executables linked against the optimized libraries between 2 and 10 times
faster. On the other hand, you will find 90% or more of
your bugs by using the debug libraries because most bugs simply pass data
to other functions that they don't expect or that don't make sense. The
consequence is that you should always use debug mode when you are still
developing your code. Only when it runs without bugs -- and under no
circumstances any earlier -- should you switch to optimized mode to do
production runs. Do not
switch to optimized mode because you get an error that you don't understand: if
the library complains about something and you ignore it, nothing good can come
out of the remainder of the run of your program.

You can switch between debug and optimized mode, at least for the example
programs, by compiling the example with either `make debug` or `make release`.
There are further [instructions](/current/users/cmake_user.html) in the
documentation describing how to set this up in your own codes.

## Should I use a debugger?

This question has an emphatic, unambiguous answer: Yes! You may get by for
a while by just putting debug output into your program, compiling it, and
running it, but ultimately finding bugs with a debugger is much faster,
much more convenient, and more reliable because you don't have to recompile
the program all the time and because you can inspect the values of
variables and how they change. Learn how to use a debugger as soon as
possible. It is time well invested.

On Linux, debuggers are almost all based on the [GNU Debugger
(GDB)](https://www.sourceware.org/gdb/). GDB itself is driven by typing
commands. If you are not familiar with this style of debugging, use the
debugger that is integrated into your Integrated Development Environment
(IDE); every decent IDE has one.

## deal.II aborts my program with an error message

You are likely seeing something like the following:

    --------------------------------------------------------
    An error occurred in line <1223> of file </.../dealii/include/deal.II/lac/vector.h> in function
        Number& dealii::Vector<Number>::operator()(dealii::Vector<Number>::size_type)
        [with Number = double; dealii::Vector<Number>::size_type = unsigned int]
    The violated condition was:
        i<vec_size
    The name and call sequence of the exception was:
        ExcIndexRangeType<size_type>(i,0,vec_size)
    Additional Information:
    Index 10 is not in the half-open range [0,10).

    Stacktrace:
    -----------
    #0  ./deliberate-mistake: foo()
    #1  ./deliberate-mistake: main
    --------------------------------------------------------

This error is generated by the following program:

``` cpp
#include <deal.II/lac/vector.h>
using namespace dealii;

void foo ()
{
  Vector<double> x(10);
  for (unsigned int i=0; i<=x.size(); ++i)
    x(i) = i;
}

int main ()
{
  foo ();
}
```

So what to do in a case like this? The first step is to carefully read what
the error message actually says as it contains pretty much all the
information you need. So let's take the error message apart:

-   The first two lines tell you where the problem happened: in the current
    case, in line 1223 of file `/.../dealii/include/deal.II/lac/vector.h` in the
    function
    `Number& dealii::Vector<Number>::operator()(dealii::Vector<Number>::size_type)`.
    This is a function in the library, not in your program.

-   The second part is the condition that should have been true but wasn't,
    leading to the error: `i<vec_size`. You can already guess
    that `i` is an index and `vec_size` the length of a vector.

-   There is more information: The exception generated is of kind
    `ExcIndexRange<size_type>(i,0,vec_size)` and the additional information says
    `Index 10 is not in the half-open range [0,10)`. In other words, the
    variable `i` has value `10`, and `vec_size` is also ten. This should already
    give you a fairly good idea what is happening: the vector has size ten, and
    following C array convention, that means that only indices zero through nine
    are valid, but ten is not.

-   The final part of the error message -- the stack trace -- tells you how
    you got to this place: reading from the bottom, `main()` called `foo()`
    which called the function that generated the error.

Taken together, this information should allow you to figure out in 80% of
cases what was going on, and fix the problem. Here, it is that we used the
condition `i<=x.size()` in the loop, rather than the correct condition
`i<x.size()`. In the remaining 20% of cases,
for example if `foo()` is a large function or if `i` is computed from other
variables, use a debugger to move up and down in the call stack and to inspect
local variables in your source code.

## The program aborts saying that an exception was thrown, but I can't find out where

deal.II reports errors in two ways. If you are doing something that can't be
right (such as accessing element 11 of a 10-element vector), it aborts the
program, as discussed in the previous question. For problems that depend on the
circumstances of a run, it uses the C++ construct `throw` to raise an exception,
in debug mode and in optimized mode. The typical case is trying to write to a
file that can't be opened (e.g. because the directory you specified in a
parameter file doesn't exist).

Most of the time, the exceptions deal.II throws are annotated with the
location and function where this exception was raised, and if you use a
`main()` function such as the one used starting in step-6, this information
will be printed. If it isn't, all you know is that an exception
was thrown, but not where or why.

To debug such problems, two approaches have proven useful:

-   Run your program in a debugger (see the question about debuggers above). You
    need to instruct the debugger to stop whenever an exception is thrown. If
    you work with gdb on the command line, then issue the command `catch throw`
    before starting the program and it will stop everytime the code executes a
    `throw` statement. Integrated development environments typically also have
    ways of switching this on. Note that not every exception that is thrown
    actually indicates an error -- sometimes, there are legitimate reasons to
    throw an exception and catch it in the calling function, so you may have to
    continue (resume) a number of times before finding the place where this
    happens.

-   Debugging by subtraction: Starting at the end of your program, remove
    one function/code block after the other until your program runs through
    without aborting. For example, if your program looked like step-6, first
    remove the graphical output, then the linear solver, then the assembly.
    The problem is in the last block you removed.

## I get an error that an object "is still used by" other objects

The error message contains something like this:

    Object of class N6dealii15SparsityPatternE is still used by 5 other objects.

    (Additional information:
      from Subscriber SparseMatrix)

What is happening is this: deal.II derives a bunch of classes from the
`EnableObserverPointer` base class and then uses the `ObserverPointer` class to
point to such objects. (Up to release 9.6, these classes were called
`Subscriptor` and `SmartPointer`.) Each object counts how many of these pointers
point to it. If the object is deleted while the counter is not zero, you get the
error above, because the remaining pointers would point to invalid memory. In
the case above, you try to delete a `SparsityPattern` object even though there
is still a `SparseMatrix` pointing to it.

The solution in cases like these is to make sure that at the time you
delete the object, no other objects still have pointers that point to it. The
stack trace shows where the object is deleted. Two common causes are:

-   The objects are declared in the wrong order. C++ destroys variables in the
    opposite order of their declaration, so declare the `SparsityPattern` before
    the `SparseMatrix` that uses it, and the `Triangulation` before the
    `DoFHandler`.

-   You call `reinit()` or `clear()` on an object that others still use. Call
    `clear()` on the objects that use it first.

If deal.II instead prints that "another exception is being processed at the
moment", then that other exception is the real problem. See the previous
question for how to find it.

## I get an error that the solver doesn't converge. But which solver?

Solvers are often deeply nested -- take a look for example at step-20 or
step-22, where there is an outer solver for a Schur complement matrix, but
both in the implementation of the Schur complement as well as in the
implementation of the preconditioner we solve other linear problems which
themselves may have to be preconditioned, etc. So if you get an exception
that the solver didn't converge, which one is it?

The way to find out is to not wait till the exception propagates all the
way to `main()` and display the error code there. Rather, you probably
don't have a Plan B anyway if a solver fails, so you may want to abort the
program if that happens. To do this, wrap the call to the solver in a
try-catch block like this:

``` cpp
  try
  {
    cg.solve (system_matrix, solution, system_rhs, preconditioner);
  }
  catch (...)
  {
    std::cerr << "*** Failure in Schur complement solver! ***" << std::endl;
    std::abort ();
  }
```

Of course, if this is in the Schur preconditioner, you may want to use a
different error message. In any case, what this code does is catch the
exceptions thrown by the solver here, or by the system matrix's `vmult`
function (if not already caught there) or by the preconditioner (if not
already caught there). If you had already caught exceptions in the `vmult`
function and in the preconditioner, then you now know that any exception
you get at this location must have been because the CG solver failed, not
the preconditioner, etc. The upshot is that you need to wrap <i>every</i>
call to a solver with such a try-catch block.

## How do I know whether my finite element solution is correct? (Or: What is the "Method of Manufactured Solutions"?)

This is not always trivial, but there is an "industry-standard" way of
verifying that your code works as intended, called the *method of
manufactured solutions*. Before we describe the method, let us point this
out: **A code that has not been verified is worthless.** You do not want to have
results in your thesis or a publication that may later turn out to be incorrect.

The idea to verify a code is that you need a problem for which you know the
exact solution. Unless you solve the very simplest possible partial
differential equations, it is typically not possible to choose a right hand
side and boundary values and then find the corresponding solution to the
PDE analytically, on a piece of paper. But you can turn this around: Let's
say your equation is <i>Lu=f</i>, then choose some function <i>u</i> and
compute <i>f=Lu</i>. The function <i>u</i> does not have to be a physically
reasonable solution. Computing <i>f</i> only involves derivatives of a known
function; for lengthy expressions, use a computer algebra program.

If you now put this particular right hand side <i>f</i> into your program
(along with boundary values that correspond to the values of the function
<i>u</i> you have chosen) you will get a numerical solution
<i>u<sub>h</sub></i> that we would hope converges against the exact
solution <i>u</i> at a particular rate, say <i>O(h<sup>2</sup>)</i> in the
<i>L<sub>2</sub></i> norm. But since you know the exact solution (you have
chosen it before), you can compute the error between numerical solution and
exact solution, and verify not only that your code converges, but also that
it shows the convergence rate you expect.

The method of manufactured solutions is shown in the step-7 tutorial
program.

## My program doesn't produce the expected output!

There are of course many possible causes for this, and you need to find out
which of these causes might be the reason. Possible places to start are:

-   Are matrix and right hand side assembled correctly? For most reasonably
    simple problems, you can compute the local contributions to these
    matrices by hand, and then compare those with the ones you compute on
    every cell of your program (remember that you can print the contents of
    the local matrix and right hand side to screen). A good strategy is also
    to reduce your problem to a 1x1 or 2x2 mesh and then print out the
    entire system matrix for comparison.

-   Do you compute the matrix you need, or its transpose? The mathematical
    literature often multiplies the equation from the right with a test
    function but that is awkward because the matrix you get this way is the
    transpose from the one you need. The deal.II documentation goes to
    lengths in multiplying test functions from the left to avoid this sort
    of error; do the same in your derivations.

-   Your constraints or boundary values may be wrong. While the
    `AffineConstraints` class and functions like
    `VectorTools::interpolate_boundary_values()` are well enough tested that
    they are unlikely candidates for problems, you may have computed constraints
    wrongly if you collect them by hand (for example if you deal with periodic
    boundary conditions or similar) or you may have specified the wrong boundary
    indicator for a Dirichlet boundary condition. Again, the solution is to
    reduce the problem to the simplest one you can find (e.g. on the 1x1 or 2x2
    mesh talked about above) and to ask the `AffineConstraints` object to print
    its contents so that you can compare it by hand with your expectations.

-   Your discretization might be wrong. Some equations require you to use
    particular (combination of) finite elements; for example, for the Stokes
    equations and many other saddle point problems, you need to satisfy an
    LBB or Babuska-Brezzi condition. For other equations, you need to add
    stabilization terms to the bilinear form; for example, advection or
    transport dominated problems require stabilization terms such as
    artificial diffusion, streamlinear diffusion, or SUPG.

-   The solver might be wrong. This can reasonably easily happen if you have
    a complex solver such as, for example, the one used in step-22. In such
    cases it has proven useful to simply replace the entire solver by the
    sparse direct UMFPACK solver (see step-29). If the output of your program is
    essentially the same as before, then the solver wasn't your problem.

-   Your assumptions may be wrong. Double check that you had the correct
    right hand side to compute the numerical solution you compare against
    your analytical one. Also remember that the numerical solution is
    usually only an approximation of the true one.

In general, if your program is not computing the output you expect, here
are a few strategies that have often worked in finding the problem:

-   Take a good look at the output you get. For example, a close look can
    already tell you if (i) the boundary conditions are correct, (ii) the
    solution is continuous at hanging nodes, (iii) the solution follows the
    characteristics of the right hand side. This may already help you narrow
    down which part of the program may be the culprit. A common mistake is also
    to have a solution that by some accident is too large by a certain factor;
    consequently, the error will not converge to zero but to some constant
    value. This, again, is easily visible from a graphical representation of the
    solution and/or the error. See also [How to plot the error as a pointwise
    function](visualization.md#how-to-plot-the-error-as-a-pointwise-function).
-   If you have a time dependent problem, run a single time step. There is no
    point in running the program for 1000 time steps if already the first one is
    wrong. Output the initial values and check them; for a multi-stage scheme,
    check *all* of them. You can also set the time step to zero: the solution
    must then not change.
-   If you still can't find what's going on, make the program as small as
    possible. Copy it to another directory and start stripping off parts
    that you don't need. For example, remove the time loop,
    adaptive refinement, and constraints.
    In this process, every time you simplify the program, verify that the
    problem is still there. If the problem disappears, you know that it must
    have been in the last simplification step. If the problem remains, it
    must be in the code that is now one step smaller.
-   [Use a debugger](#should-i-use-a-debugger).

## The error doesn't go down below 10<sup>-8</sup>!

First: If the error converges to zero, then you are basically doing
something right already. Congratulations!

As for why the error does not converge any further, there are two typical
cases what could be the reason:

-   While the discretization error should converge to zero, the error of
    your numerical solution is composed of both the discretization error and
    the error of your linear or nonlinear solver. If, for example, you solve
    the linear system to an accuracy of 10<sup>-5</sup>, then there will be
    a point where the discretization error will get smaller than that by
    using finer and finer meshes but the solver error will not become
    smaller any more. To continue observing the correct convergence order,
    you will also have to solve the linear system with more accuracy.

-   If you compute the error through an external program, for example by
    writing out the solution to a file and reading it from another program
    that knows about the exact solution, then you need to make sure you
    write the solution with sufficient accuracy. The default setting of C++
    writes floating point numbers with 6 digits, so if you
    want to make sure that your solution is correct to 10<sup>-10</sup>, for
    example, you'll have to write out the solution with more than 10 digits.

## My code converges with one version of deal.II but not with another

The problem could be anywhere in the functions you call from deal.II, so find
the first place in your program where the two versions give different results:

1.  Install both versions into separate directories, say `install-good` and
    `install-bad`, and build your program once with each of them, from the same
    source files:

    ``` bash
    cmake -S application -B app-good -DDEAL_II_DIR=/path/to/install-good
    cmake -S application -B app-bad -DDEAL_II_DIR=/path/to/install-bad
    cmake --build app-good
    cmake --build app-bad
    ```

2.  Print a number that describes the state of the program, for example after
    assembly:

    ``` cpp
    std::cout << "Linear system: " << system_matrix.l1_norm() << ' '
              << system_rhs.l2_norm() << std::endl;
    ```

3.  If the two runs differ there, put `abort()` after that statement and move
    the output to an earlier place: to the local matrix on the first cell, or to
    the mesh. If they agree, move it to a later place.

If you can build deal.II yourself, `git bisect` finds the commit that caused the
difference. Either way, [tell us](getting-help.md) what you found.

## My Newton method for a nonlinear problem does not converge (or converges too slowly)!

Newton methods are tricky to get right. In particular, they sometimes
converge (if slowly) even though the implementation has a bug because all
that is required for convergence is that the search direction is a
direction of descent; consequently, if for example you have the wrong
matrix, you may compute something that is a direction of descent, but not
the full Newton direction, and so converges but not at quadratic order.

Here are a few considerations for implementing Newton's method for
nonlinear PDEs:

-   Try it with a linear program by removing all the nonlinearities in your
    problem. Your Newton iteration must converge in a single step, i.e. the
    Newton residual must be zero at the beginning of the second iteration.
    If that's not the case, something is wrong in your implementation.

-   Newton's iteration will converge with optimal order for the problem
    *R(u)=0*, where *R* may be thought of as a residual, if you
    <i>consistently</i> compute the Newton residual
    *(φ<sup>i</sup>, R(u<sup>k</sup>))* and the Newton (Jacobian) matrix
    *R'(u<sup>k</sup>)*. If you have
    a bug in either of the two, your method may converge, but typically at a
    (much) lower rate and with consequently many more iterations.

    Consequently, one way to debug Newton's methods is to verify that the Newton
    matrix and Newton residual are matching in their code. However, if you
    have a matching bug in <i>both</i> of the matrix and right hand side
    assembly, then your Newton method will converge with correct order but
    against the wrong solution.

-   If you have nonzero boundary values for your problem, set the correct
    boundary values for the initial guess and use zero boundary values for
    all following updates. This way, the updated
    *u<sup>k+1</sup> = u<sup>k</sup> + δ u<sup>k</sup>*
    already has the right boundary values for all following iterations, where
    *δ u<sup>k</sup>* is the Newton update.

-   If your problem is strongly nonlinear, you may need to employ a line
    search where you compute
    *u<sup>k+1</sup> = u<sup>k</sup> + α δ u<sup>k</sup>*
    and successively try *α=1, α=1/2, α=1/4*, etc., until the
    residual computed for *u<sup>k+1</sup>* for this *α* is smaller than
    the residual for *u<sup>k</sup>*.

-   A rule of thumb is that if your problem is strongly nonlinear, you may
    need 5 or 10 iterations with a step length *α* less than one, and
    all following steps use the full step length *α=1*.

-   For most reasonably behaved problems, once your iteration reaches the
    point where it takes full steps, it usually converges in 5 or 10 more
    iterations to very high accuracy. If you need significantly more than 10
    iterations, something is likely wrong.

## Printing deal.II data types in debuggers is barely readable!

Indeed. Plain gdb prints many lines of nested base classes for a cell iterator.
Fortunately, this can be simplified to this:

``` text
$3 = {
  triangulation = 0x4a1556,
  dof_handler = 0x7fffffffdac8,
  level = 2,
  index = 52
}
```

All you need is some code that goes into your `$HOME/.gdbinit` file. It also
covers `Point`, `Tensor`, and `Vector`. See the
[instructions](/current/users/gdb.html).

gdb can also pretty print many of the `std::XXX` classes, but not all linux
distributions have it configured this way. To enable this, follow the
instructions [from this
website](https://sourceware.org/gdb/wiki/STLSupport). The little python
snippet can be placed as a separate python block into `.gdbinit`.

## How do I debug MPI programs?

Debugging parallel programs is frustrating even to experienced programmers.
There are parallel debuggers that can deal with MPI, for example
[TotalView](https://totalview.io) and [Linaro
DDT](https://www.linaroforge.com/linaro-ddt). With or without them, here are a
few strategies that have helped us in the past:

-   Try to reduce the problem to the smallest one you can find: The smallest
    mesh, the smallest number of processors. Reducing the number of
    processors needed to demonstrate the bug must be your highest priority.

-   Run all processes on a single machine, for example with
    `mpirun -np 4 ./myexecutable` on a workstation or a laptop.

-   Try to figure out which MPI process (the MPI rank) has the problem, for
    example by printing the output of
    `Utilities::MPI::this_mpi_process(MPI_COMM_WORLD)` at various
    points in your program.

-   If you know which MPI process has the problem, attach a debugger to it: let
    each process print its MPI rank and its process id (using the system
    function `getpid`) at the very beginning of the program, followed by
    `sleep(60);` so that you have time to attach. In `gdb`, the command is
    `attach <pid>`. Then type `continue` to let the program run until it aborts,
    and inspect its state there.

-   If finding out which MPI process has the problem turns out to be too
    complicated, or if it isn't predictable which process will produce an
    error, then there is a fallback option: attach a debugger to
    <i>every</i> MPI process. This is awkward to do by hand, but there is a
    shortcut: under linux (or any other unix system) you can run
    the program as in

<!-- -->

      mpirun -np 4 xterm -e gdb --args ./my_executable

The equivalent for macOS is

      mpirun -np 4 xterm -e lldb -f ./my_executable

In this example, we start 4 MPI processes; in each of these 4 processes, we
open an `xterm` window in which we start an instance of `gdb`/`lldb` with the
executable. You'd then `run` the executable in each of the 4 windows, and
debug it as you usually would. To find out which
gdb window belongs to which MPI rank, you can type the command

      !env | grep RANK

into the gdb window (this works with OpenMPI at least).

## I have an MPI program that hangs

Apart from programs that segfault or that run onto a failing assertion
(both cases that are relatively easy to debug using the techniques above),
programs that just hang are the most common problem in parallel
programming. The typical cause for this is that there is a point in your
program where all or some MPI processes expect to get a message from a
process X (e.g. in a global communication, say MPI\_Reduce, MPI\_Barrier, or
directly in point-to-point communications) but process X is not where it
should be -- for example, because it is in an endless loop, or -- more
likely -- because process X didn't think that it should participate in this
communication. In either case, the other processes will wait forever for
process X's message and deadlock the program. An example for this case
would go like this:

``` cpp
  void assemble_system ()
  {
    // optimization in case there is nothing to do; we won't
    // have to initialize FEValues and other local objects in
    // that case
    if (tria.n_locally_owned_active_cells() == 0)
      return;

    ...
    for (cell = ...)
      if (!cell->is_ghost() && !cell->is_artificial())
        ...do the assembly on the locally owned cells...

    system_rhs.compress();
  }
```

Here, the call to `compress()` at the end involves communication between
MPI processes. In particular, say, it implies that process Y will wait for
some data from process X. Now what happens if process X realizes that it
doesn't have any locally owned cells? In that case, process X will quit the
function at the very top, and will never call `compress()`. In other words,
process Y will wait forever, possibly making process Z wait further down
the program etc. In the end, the program will be deadlocked.

The goal of debugging the program must be to find where individual
processes are stopped in order to determine which incoming communication
they are waiting for. If you attached a debugger to the program above,
you'd find for example that all but one process is stopped in the call to
`compress()`, and the one remaining process is stopped in some other MPI
call, then you already have a good idea what may be going on.
