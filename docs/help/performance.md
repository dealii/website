Performance and parallel computing
==================================

How to make programs fast, and how to use threads and MPI.

## My program is slow!

This is a problem that is true for a lot of us. The question is which part
of your program is causing it. Before going into more detail, there are,
however, some general observations:

-   Running deal.II programs in debug mode will take, depending on the program,
    between 2 and 10 times as long as in optimized mode. If you are using the
    standard setup for your own `CMakeLists.txt` file (described in the
    [documentation](/current/users/cmake_user.html)), then
    compiling your code with `make release` will both compile your code at a
    higher optimization level and link it against the optimized version of
    deal.II.

-   A typical finite element program will spend around one third of its time
    in assembling linear systems, around one half in solving these linear
    systems, and the rest of the time on other things. If your program's
    percentages significantly deviate from this rule of thumb, you know where
    to start.

-   There is a rule that says that even the best programmers are unable to
    point out where in the program the most CPU time is spent without some
    form of profiling. If you
    start optimizing without first profiling, you will likely pick the simplest
    places to optimize, not the ones with the biggest impact.

So how can you find out which parts of the program are slow? There are two
tools that we've really come to like, both from the
[valgrind](https://valgrind.org/) project: callgrind and cachegrind.
Valgrind essentially emulates what your CPU would do with your program and
in the process collects all sorts of information. In particular, if you run
your program as in

      valgrind --tool=callgrind ./myprogram

(this will take around 10 times longer than when you just call `./myprogram`
because of the emulation) then the result will be a file in this directory that
contains information about where your program spent its time. There are a number
of graphical frontends that can visualize this data, for example
[KCachegrind](https://kcachegrind.github.io/). Pictures of how this output looks
can be found in the introduction of step-22. It typically shows how much time
was spent in each function and a call graph of which functions were called from
where.

Valgrind's cachegrind can show you source line for source line how many
instructions were executed there, and how many memory accesses (as well as cache
hits and misses) were generated. See the valgrind manual for more information.

Run valgrind on the optimized executable, since that is the one you will use for
long expensive runs.

## Does deal.II support multithreading (shared memory parallelism)?

Yes. deal.II supports multithreading with the help of the
[Taskflow](https://taskflow.github.io/) library.

Many operations within deal.II are parallelized with threads, but in practice,
the majority of compute time in most codes is spent on assembling linear systems
and on solving them. The former happens in user code, and so parallelization of
assembly has to happen there -- see for example step-9 and a number of other
programs that use the `WorkStream` framework. Parallelizing the solver using
threads is more difficult because, typically, most of the time is spent in the
preconditioners that are very difficult to parallelize with threads. If run time
is a critical concern for you, you should consider parallelizing via message
passing -- see the next section.

By default, deal.II uses as many threads as there are processor cores. If you
run several MPI processes on one machine, `MPI_InitFinalize` divides the cores
among them. To use fewer threads, pass the number as the third argument of
`MPI_InitFinalize`, call `MultithreadInfo::set_thread_limit()`, or set the
environment variable `DEAL_II_NUM_THREADS`. Some BLAS libraries start their own
threads, which you can typically limit with `OMP_NUM_THREADS`.

The PETSc wrappers do not support multithreading, so you need to run with one
thread per process if you use them.

See the documentation module on
[threads](/current/doxygen/deal.II/group__threads.html) for more information.

## Does deal.II support parallel computing with message passing?

Yes, and it has been shown to scale to more than 300,000 processor cores.
You should take a look at the documentation module on
[parallel computing](/current/doxygen/deal.II/group__distributed.html),
as well as the step-40 tutorial program.

## How do I access the whole vector in a parallel MPI computation?

Note that this causes a bottleneck for large scale computations and you
should try to use a parallel vector with ghost entries instead. If you
really need to do this, create a `Vector<double>` from your parallel vector.
You can find this being done in step-17 if you search for
`localized_solution`.

## One statement/block/function in my MPI program takes a long time

Let's say you have a block of code that you suspect takes a long time and
you want to time it like this:

``` cpp
  Timer t;
  t.start();
  my_function();
  t.stop();
  if (my MPI rank == 0)
    std::cout << "Calling my_function() took " << t.wall_time() << " seconds." << std::endl;
```

The output is large, so you think that you should focus your efforts on
optimizing this function. But in an MPI program, this isn't always true.
Imagine, for example, that the function looked like this:

``` cpp
  void my_function ()
  {
    double val = compute_something_locally();
    double global_sum = 0;
    MPI_Reduce (&val, &global_sum, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
    if (my MPI rank == 0)
      std::cout << "Global sum = " << global_sum << std::endl;
  }
```

In the call to `MPI_Reduce`, processor zero has to wait till everyone has sent
their value. If processor X is still busy doing something else (stuff above the
call to `my_function`), then processor zero will wait for quite a while, even
though `my_function` itself is not expensive. In this case you need to make the
"something else on processor X" faster, not `my_function`.

To find out whether this is really the problem, here is a simple way to see
what the "real" cost of `my_function` is:

``` cpp
  Timer t;
  MPI_Barrier (MPI_COMM_WORLD);
  t.start();
  my_function();
  MPI_Barrier (MPI_COMM_WORLD);
  t.stop();
  if (my MPI rank == 0)
    std::cout << "Calling my_function() took " << t.wall_time() << " seconds." << std::endl;
```

This way, you really only measure the time spent between when all
processors have finished doing what they were doing before, and when they
are all finished doing what they needed to do for `my_function`.

The `Timer` class can also do this for you: if you create it as
`Timer t(MPI_COMM_WORLD, true)`, it starts on all processes at the same time,
and `t.print_last_lap_wall_time_data(std::cout)` prints the minimum, maximum,
and average over all processes.
