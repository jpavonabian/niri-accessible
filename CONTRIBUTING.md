# Contributing

*[Leer en español](CONTRIBUTING.es.md)*

Contributions are welcome: issues, fixes, translations and pull requests.

## Developer Certificate of Origin (DCO)

Every commit in a pull request must be signed off, certifying the
[Developer Certificate of Origin](DCO): that you wrote the change, or
otherwise have the right to submit it under this project's licence (GPL-3.0).
It is not a copyright assignment: you keep the copyright of your work.

Signing off means adding this line at the end of the commit message, with
your real name and the email of your commits:

```
Signed-off-by: Your Name <you@example.org>
```

Git adds it for you with `-s`:

```bash
git commit -s
```

If you forgot it, sign off the last commit with `git commit --amend -s`, or
every commit of your branch with `git rebase --signoff main`, and then push
again with `git push --force-with-lease`.

A check on every pull request makes sure all its commits are signed off.
