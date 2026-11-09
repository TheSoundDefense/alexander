import math
from random import random

def getRandomNormalValue(mean: int, sdev: float):
    """Return a random number using the Box-Muller transform algorithm."""
    u1 = random()
    u2 = random()
    while u1 == 0:
        u1 = random()
    while u2 == 0:
        u2 = random()
    r = math.sqrt(-2.0 * math.log(u1))
    theta = 2.0 * math.pi * u2
    u0 = r * math.cos(theta)
    return mean + (sdev * u0)

def weightedRandom(min: int, max: int, mean: int = None, sdsize: float = 0.33) -> int:
    """Returns a random number between min and max, biased toward
    the mean.
    """

    if min > max:
        raise ValueError("Min cannot be larger than max.")

    if min == max:
        return min

    # If no mean was provided, just obtain a uniform random number.
    if mean == None:
        return (random() * (max - min)) + min

    # Determine the standard deviation. This will be 1/3 of the difference
    # between the mean and the min, or the mean and the max, whichever is
    # larger. (Unless a different sdsize is specified.)
    minDiff = mean - min
    maxDiff = max - mean
    minBased = minDiff >= maxDiff
    sdev = (minDiff * sdsize) if minBased else (maxDiff * sdsize)
    oppositeScale = (maxDiff / minDiff) if minBased else (minDiff / maxDiff)

    randNum = getRandomNormalValue(mean, sdev)

    # If we're min-based and our number is larger than the mean, or if
    # we're max-based and our number is smaller than the mean, we need to
    # adjust the number so it fits into the different scale of the
    # opposite side.
    if (minBased and randNum > mean) or ((not minBased) and randNum < mean):
        randNum = ((randNum - mean) * oppositeScale) + mean

    # Trim the number so it falls within our bounds.
    if randNum < min:
        randNum = min
    elif randNum > max:
        randNum = max

    return randNum
    