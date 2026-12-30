# Changelog

## 0.2.2 (first public version)

- In `.git`, the examples of hooks, `info/exclude` and `description` now count: Git does not rewrite them.
- A purpose, a task or an agent made only of invisible characters makes the record unusable.

## 0.2.1 (not released)

- In `.git`, only the files that Git rewrites for itself are skipped. Any other file there counts, so a program cannot be hidden in it.

## 0.2.0 (not released)

- A file deleted by a tool that is not in the new optional list `deletes` is out of the rules, even if the record calls it an edit.
- Deleted files are listed in the result.
- Snapshots skip what Git keeps for itself, except its settings and its hooks.

## 0.1.0 (not released)

- First version.
