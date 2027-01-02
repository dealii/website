C++ questions
=============

Questions about C++ that come up when working with deal.II.

## Is there a good introduction to C++?

There are of course many good books and online resources that explain C++.
[learncpp.com](https://www.learncpp.com/) is a tutorial that starts from the
beginning, and [cppreference.com](https://en.cppreference.com/) is a reference
for the language and its standard library.

If you have little experience with developing software, [Software
Carpentry](https://software-carpentry.org/) teaches the basics to people who use
scientific computing.

## Why use templates for the space dimension?

The fundamental motivation for this is to use dimension-independent programming,
i.e. you want to write code in such a way that it looks exactly the same in 2d
as in 3d (or 1d, for that matter). The step-4 tutorial program shows how this
works.

One could also store the space dimension in a member variable of each object.
Templates have two advantages over this:

-   **Speed:** the compiler knows the dimension, so it can unroll loops over
    `dim`, and a `Point<dim>` can store its coordinates without allocating
    memory on the heap.

-   **Type safety:** a 2d point is not the same as a 3d point. If you use 2d
    points to initialize a 3d quadrature formula, you get an error when you
    compile the program, not when you run it.

The downsides are that error messages that involve templates are hard to read,
and that compiling templates is slow.

## Why do I need to use `typename` in all these templates?

Because the compiler can't know on its own that a name is a type if it depends
on a template argument. Take this example:

``` cpp
  template <int dim>
  void f (const DoFHandler<dim> &dof_handler)
  {
    typename DoFHandler<dim>::active_cell_iterator cell = dof_handler.begin_active();
  }
```

When the compiler reads this function, it doesn't know yet what `dim` is. There
could be a specialization, say of `DoFHandler<2>`, in which
`active_cell_iterator` is a variable and not a type. C++ therefore assumes that
such a name is *not* a type, unless you say so with the keyword `typename`.

You can often avoid the question by using `auto`:

``` cpp
    auto cell = dof_handler.begin_active();
```

## Why do I need to use `this->` in all these templates?

This has the same reason as in the previous question: the compiler doesn't know
yet what the template argument is. Consider this piece of code:

``` cpp
  template <int dim>
  class Base
  {
  public:
    void f();
  };

  template <int dim>
  class Derived : public Base<dim>
  {
  public:
    void g()
    {
      f();       // error: f is not found
      this->f(); // works
    }
  };
```

The call `f()` does not depend on `dim`, so the compiler looks for the function
right away. It does not look into `Base<dim>`, because there could be a
specialization, say of `Base<2>`, that has no function `f`. If there is a global
function `f`, the compiler silently calls that one instead.

Since `this` depends on `dim`, writing `this->f()` tells the compiler to wait
until it knows what `dim` is, and then to look into the base class as well.

## Can I convert Triangulation cell iterators to DoFHandler cell iterators?

Yes. You can also convert between iterators belonging to different
DoFHandlers as long as they are based on the identical Triangulation:

``` cpp
for (const auto &cell : triangulation.active_cell_iterators())
  {
    const auto dof_cell = cell->as_dof_handler_iterator(dof_handler);
    ...
  }
```
