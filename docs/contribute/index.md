Development
===========

Development takes place on [GitHub](https://github.com/dealii/dealii). If you
are new, start with [How to participate](../community/participate.md), which
explains how to submit your first patch.

- Test results: [regression tests](https://cdash.dealii.org/index.html),
  [performance tests](https://cdash.dealii.org/performance/index.html), and
  [GitHub Actions](https://github.com/dealii/dealii/actions) for pull requests
- [Coding style and pre-commit checks](style.md), and the [coding
  conventions](/developer/doxygen/deal.II/CodingConventions.html) in the manual
- [Writing documentation](documentation.md)
- [Testsuite](testsuite.md)
- [CMake internals](cmake-internals.md)
- [Porting to new systems](porting.md)
- [Packaging](packaging.md)
- [DOIs for tutorial and code gallery programs](gallery-doi.md)

## Commit authorship

We require that all the commits are made with a valid name ("Firstname
Lastname") and a valid email address. This is mainly so we can attribute
contributions to you for each release and to be able to track the number of
contributors over time. You can check your setting using:

    $ git config --global -l
    user.name=John Doe
    user.email=john.doe@gmail.com

For more details on how to change your username or email and how to fix older
commits, please see the excellent guide at
<https://www.git-tower.com/learn/git/faq/change-author-name-email>

A short list of instructions to update an open pull request with more than one
commit:
<https://www.deployhq.com/git/faqs/update-author-committer-multiple-git-commits>

For main developers: If commits or email addresses need to be modified after
they are merged to master, see
<https://github.com/dealii/dealii/blob/master/.mailmap>
