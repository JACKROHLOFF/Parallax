---
title: 46 methods answer with a fixed value from the factory although Darling's own source has them
area: discovery
status: new
certainty: hypothesis
apps: 
functions: 
counted: 
needs: factory's CoreData
duplicates:
---

## Expected
What the merged source can do is what an app gets.

## Actual
The generated frameworks hold a category with a fixed or empty answer for them, for example `-[NSFetchedResultsController fetchedObjects]` nil, `-[NSManagedObject hasChanges]` NO, `-[AVAsset commonMetadata]` empty. Where a category and a class have the same method, the category wins.

That the two are there is measured in the source. That both are laid down together, and the category really wins, is a hypothesis.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `python3 -B gates.py --doubles` lists them all, with both answers.

## Reproduce
A Darling with the factory's CoreData laid over the merged source: a small model with one record, `[controller performFetch:]`, then `fetchedObjects`. nil: the bug is real. One record: close this.

## Affected
Apps with Core Data lists and films with metadata, if real.

## Suggested repair
Leave these methods out when a framework is generated over the merged source (`have.py` against the newest build).

## Test result
