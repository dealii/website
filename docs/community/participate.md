How to participate
==================

deal.II is a community project that lives by the participation of its members,
and that includes you. You don't have to write code:

- Answer questions in the [online
  forum](https://groups.google.com/d/forum/dealii).
- Join the chat at [#dealii:matrix.org](https://matrix.to/#/#dealii:matrix.org).
- Report [bugs](https://github.com/dealii/dealii/issues).
- Improve the documentation. Most of it is written by people who already know
  what a function does, and may miss what you need to learn it. If something was
  hard to understand, rewrite it and send us the new text.
- Add your pictures to the [gallery](gallery.md), or your program to the
  [code gallery](https://github.com/dealii/code-gallery).

If you want to write code, good places to start are:

- functions from your own project that could be useful to others
- the [starter
  projects](https://github.com/dealii/dealii/issues?q=is%3Aissue+is%3Aopen+label%3A%22Starter+project%22)
  and the other [open issues](https://github.com/dealii/dealii/issues)

Your first patch
----------------

Every improvement is welcome, even the correction of a single typo. If you have
only a small change and don't know Git, send it to the
[forum](../help/getting-help.md), and we will make sure that it gets included.
Otherwise:

1.  Create a [GitHub](https://github.com/dealii/dealii) account and *fork*
    deal.II with the button at the top right of the page.
2.  *Clone* your fork to your computer.
3.  Create a *branch* for your changes, based on `master`.
4.  Make your changes and *commit* them. The first line of the commit message is
    a short summary. Before you commit, run `./contrib/utilities/indent`, which
    [formats the code](../contribute/style.md). If you add a feature, add a note
    to `doc/news/changes/minor`, `major`, or `incompatibilities`.
5.  *Push* the branch to your fork.
6.  Open a *pull request* on GitHub. Other developers review your changes and
    may ask for modifications, and the tests run automatically. Then one of the
    principal developers merges your branch.

Wolfgang Bangerth shows all steps in [video lecture
32.8](https://www.math.colostate.edu/~bangerth/videos.676.32.8.html). See also
GitHub's pages on [forks](https://help.github.com/articles/fork-a-repo/) and
[pull requests](https://help.github.com/articles/about-pull-requests/), and
[CONTRIBUTING.md](https://github.com/dealii/dealii/blob/master/CONTRIBUTING.md)
for the license terms and the rules for using AI tools. The pages about
[development](../contribute/index.md) have the details.

### An example

On the command line, steps 2 to 5 look like this:

``` sh
git clone git@github.com:<username>/dealii.git
cd dealii
git checkout -b my_amazing_new_feature
# ... edit files ...
./contrib/utilities/indent
git add README.md               # the files you have changed
git commit -m "A short description of my changes"
git push -u origin my_amazing_new_feature
```

`git status` shows which files you have changed, and `git diff` shows the
changes.

## What we look for in contributions

If you think your addition is interesting to others, there most probably is a
way to get it into the library! We look at whether it

-   is useful to others;
-   fits into the general framework. If it requires the installation of another
    library, there must be a way to disable it on machines that do not have this
    library;
-   is documented;
-   checks for errors through assertions.

You are credited as the author of your code.
