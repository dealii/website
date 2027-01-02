Getting help
============

Before you ask, look at the [collected answers](index.md), the
[tutorial](/current/doxygen/deal.II/Tutorial.html), and the
[manual](/current/doxygen/deal.II/).

Forum and chat
--------------

- **[deal.II discussion group](https://groups.google.com/d/forum/dealii)**, or
  by [email](mailto:dealii@googlegroups.com): the place for questions of any
  kind about using deal.II. Developers also announce new features there.
- **Chat** at [#dealii:matrix.org](https://matrix.to/#/#dealii:matrix.org).
- **[GitHub issues](https://github.com/dealii/dealii/issues)**: bug reports and
  feature requests.

For questions that you don't want to discuss in public, write to any of the
[principal developers](../community/team.md#principal-developers).

## I'm stuck!

If you don't know where to start with something new, check whether one of the
[tutorial programs](/current/doxygen/deal.II/Tutorial.html) already has
something that's close to what you want. If your program doesn't do what it
should, try the strategies on the [debugging page](debugging.md).

If that doesn't help, feel free to ask in the discussion group! It is also worth
subscribing: reading it gives you background information on things others are
working on that may help you when you want to do something similar.

When asking for help, be specific. We frequently get mail of the following kind:

<pre>
  I'm trying to do X. This works fine but it fails when I try to transfer
  the data to my MyClass::Estimator object. I tried to use something
  similar to what's done in a couple of tutorial programs but it doesn't
  work. I'm new at C++ and I just can't seem to get the syntax right.
</pre>

This message doesn't contain nearly enough information for anyone to really
help you: we don't know what `MyClass::Estimator` is, we don't know how you
try to transfer data, we haven't seen your code, and we haven't seen the
compiler's error messages. So please include:

-   what you are trying to do, and what happens instead;
-   the complete error message, copied as text;
-   the code in question, ideally as a small program that shows the problem;
-   your version of deal.II and how you installed it.

## I'm not sure the discussion group is the right place to ask ...

Yes, it probably is. Please direct your questions to the group and
not to individual developers:

-   Others might have similar questions in the future and can search the
    archives.
-   There are many active users in the group that are happy to
    help. There probably is someone who did something very similar before.
-   We typically prioritize questions in the group over emails sent directly to
    us.

Don't be afraid. There are no stupid questions (only off-topic ones).
Everyone started out at some point. Asking the questions in the open
helps us improve the library and documentation.
