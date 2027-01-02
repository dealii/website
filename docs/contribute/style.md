Coding style and pre-commit checks
==================================

We enforce certain code formatting and prevent other stylistic issues
automatically.

deal.II uses clang-format 23.1 to normalize indentation across all source files.
clang-format is a program that, like a compiler, reads the lines of code in a
file, but then simply prints it out again in a way that uses a common style; for
example, it uses a common maximal line length, knows whether or not there should
be a space between an `if` and the opening parenthesis, and so on. The behavior
of clang-format is controlled by a style file that is provided at

``` bash
${SOURCE_DIR}/.clang-format
```

Running clang-format (see below) will apply formatting automatically to source
files, but there are other tasks one often wants to perform around the idea of
uniform indentation. As a consequence, the `make indent` and
`./contrib/utilities/indent` steps mentioned below also report other potential
problems in modified files. As a consequence, you should run one of the other of
these steps locally before you create a pull request (see [How to
participate](../community/participate.md#your-first-patch)): if you don't, and
if there is a problem in the files you are submitting in the pull request, the
continuous integration tester (which also runs these same scripts) will flag
your pull request and it can't be merged.

Specifically, the indent script does the following things:

1.  Format all header, source, and .inst.in files using clang-format.
2.  Fix permissions and line endings (for example remove executable bits for
    source files, and remove whitespace at the end of source files).
3.  Check for valid authorship of your commits.
4.  Check the license headers of the changed files.

If you don't have the right version of clang-format, run
`./contrib/utilities/download_clang_format` or
`./contrib/utilities/compile_clang_format` once. The indent script then finds it
automatically.

### clang-format -i

Before a commit, you could manually run

``` bash
clang-format -i <file>
```

on each of the files you have edited or changed in other ways. This will make
sure indentation is conforming to the style guidelines outlined in this page.

### make indent

The manual process described above is cumbersome. Consequently, and more easily,
you can just run

``` bash
make indent
```

from inside your build directory, to indent all source files that have been
changed recently. If the system you are working on has more than one version of
clang-format installed (or if it is not in the path) you should replace the
above make indent command with

``` bash
make DEAL_II_CLANG_FORMAT=/path/to/clang-format-23.1 indent
```

to point to the correct executable.

### contrib/utilities/indent

Alternatively, for example if you don't have a build directory (maybe because
you just wanted to change a few lines of the documentation, rather than build a
complete version of deal.II), you can also just run the following command in the
source directory:

    ./contrib/utilities/indent

This is equivalent to running `make indent` in the build directory.

### pre-commit hook

If you want to make sure that the indenting is correct for all your commits, you
might want to set up a pre-commit hook. One way to do so, is to copy
`${SOURCE_DIR}/contrib/git-hooks/pre-commit` to
`${SOURCE_DIR}/.git/hooks/pre-commit` and make sure it is executable.

## Pre-commit

This documents the use and setup of `pre-commit`
as a tool for locally running some quick checks on each commit.

### What it does

The tool is used to set up a so-called git hook,
which is practically a program call inserted into the sequence of steps
performed by `git` on each call of `git commit`.
In this specific case,
the hook runs a few checks on all files in the staging area,
before the actual commit step.
If any checks fail, the commit will not be added to the history.

Let's motivate this by an example. Say you forgot to format a C++ source file in
a pull request. Without `pre-commit` you will get a notification once the
`indent` CI check has failed on GitHub. But at that point you might already be
working on something else, so you will have to switch contexts again to fix the
formatting issue in your PR. With `pre-commit` you will be notified quite
immediately during `git commit` so you can fix the issue right away.

For an extensive documentation
see the [pre-commit project page](https://pre-commit.com/).

### How to set up

#### Installation of the tool

Depending on your Python setup/preference, you can either install the tool
through a python package manager, e.g., `pip` or `conda`, or through your system
package manager, e.g., `apt` or `dnf`.

#### Manual usage

At this point you can already run the tool in any repo with a valid config file
(`.pre-commit-config.yaml`) by typing `pre-commit run` in your console/terminal.
This will run the configured checks on all files in the git staging area,
i.e., everything under 'Changes to be committed' shown after `git status`.

You can also run the checks on all files in the repository by calling
`pre-commit run --all-files`.

#### Installation of the hook

To automatically execute `pre-commit run` during `git commit`
call `pre-commit install` once per repository where you want to enable this.

### What it checks

Since some check names can be cryptic we will quickly go over what each check
does

1.  `check for added large files` ensures that no files above 8MB end up in the
    repository. (Note: limit can be increased if necessary)
2.  `check for merge conflicts` ensures that this commit does not introduce a
    merge conflict by not being up to date with the remote branch.
3.  `check json/toml/yaml` all these check indentation and syntax of JSON, TOML,
    and YAML files respectively.
4.  `fix end of files` ensures that all files end in a single newline, i.e. no
    additional empty lines.
5.  `don't commit to branch` ensures that you don't accidentally commit to the
    master branch of your fork. (Which makes it easier to stay up to date and to
    squash commits in pull requests.)
6.  `trim trailing whitespace` ensures that all lines in text files end without
    any spaces.
7.  `Detect hardcoded secrets` checks to see if any passwords or similar are
    stored openly in a file.
8.  `clang-format` runs clang-format on all C++ source files.
    to ensure they meet the format specifications of deal.II.
9.  `black` formats all Python files.
10. `typos` runs a spell checker on text files (including source files).
11. `Detect '#include' cycles` checks that header files don't include each other
    in a circle.
12. `Detect merge commits` ensures that your feature branch contains no merge
    commits.
