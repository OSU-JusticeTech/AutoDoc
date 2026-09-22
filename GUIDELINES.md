# Contribution Guidelines

## Branches
Work should be done on seperate branches which are unique to task being worked on. The branch name should be formatted to the first initial, last initial, subsystem, feature:
- ah/backend-initial
- ah/frontend-touchup
- etc

## Commit Format
The commit should describe the subsystem that you are editing and the explanation of the changes:
"Changes frontend page alignment"
"Creates initial database"
"Updates folder organization for python backend"

Each commit should only describe the changes in the files which means do not commit 

## Committing to Main
Commits to main should happen through a [pull request](https://github.com/jumping-spoon-29/AutoDoc/pulls) on GitHub. All documentation must be complete before changes are merged to main. Merge requests will be reviewed by the group leader and optionally by other teammates who did not work on the pull.

The branch used for the pull request will be deleted after the merge is accepted.

## Python
Parameters and return types of functions **must be explicitly typed**.