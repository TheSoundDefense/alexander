from contextlib import contextmanager
from functools import wraps
import signal
from typing import Generic, TypeVar

from interactions import AutocompleteContext, Embed, InteractionContext

from utils.locks import GetCacheLock
from utils.os import isWindows

T = TypeVar('T')

class TimeoutException(Exception):
    pass

def timeout_handler(signum, frame):
    raise TimeoutException

@contextmanager
def timeout(seconds: int):
    """A context manager used to forcibly time code out if it takes more
    than a certain number of seconds to complete. Does nothing on Windows.

    Usage:
        with timeout(seconds=10):
            execute_code()
    """
    # If this is a Windows system, SIGALRM does not exist. Do nothing.
    if isWindows():
        try:
            yield
        except Exception:
            raise
        return

    # Replace the SIGALRM handler with our own.
    original_sigint_handler = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, timeout_handler)
    try:
        # Set a timer.
        signal.alarm(seconds)
        yield
    except TimeoutException:
        raise
    finally:
        # Unset the timer.
        signal.alarm(0)
        # Reset the SIGALRM handler.
        signal.signal(signal.SIGALRM, original_sigint_handler)

class CacheItemLockedException(Exception):
    pass

class LockableCache(Generic[T]):
    r"""A cache for managing data items.
    
    Each cache entry can be locked, which prevents all access to that
    cache item and throws an error. It also invalidates the cache item
    by clearing it from the cache. When the item is unlocked, it must be
    repopulated.

    A type should be provided when instantiating a LockacheCache, e.g.
    LockableCache\[BasePlayer\]().
    """
    def __init__(self):
        self.contentMap: dict[str, T | None] = {}
        self.lockedMap: dict[str, bool] = {}

    def initializeKeys(self,
                       keys: list[str],
                       initialValue: T | None = None):
        """Gives each of the provided keys an initial value in the cache."""
        for key in keys:
            self.contentMap[key] = initialValue
            self.lockedMap[key] = initialValue

    def isLocked(self, key: str) -> bool:
        """Returns true if the item is locked in the cache."""
        return key in self.lockedMap and self.lockedMap[key]

    def __getitem__(self, key: str) -> T | None:
        with GetCacheLock(key):
            if self.isLocked(key):
                raise CacheItemLockedException("This data is currently locked for "
                                            "manual editing. Please try again soon.")
            if key not in self.contentMap:
                return None
            return self.contentMap[key]
        
    def __setitem__(self, key: str, value: T):
        with GetCacheLock(key):
            if self.isLocked(key):
                raise CacheItemLockedException("This data is currently locked for "
                                            "manual editing. Please try again soon.")
            self.contentMap[key] = value

    def lock(self, key: str):
        """Lock and evict an item in the cache."""
        with timeout(seconds=10):
            with GetCacheLock(key):
                if self.isLocked(key):
                    raise CacheItemLockedException("This item is already locked "
                                                   "for editing.")
                self.lockedMap[key] = True
                # Remove the item from the cache, because once it's been locked
                # for editing, we should assume the cached object is invalid.
                # Make sure the key stays, however.
                self.contentMap[key] = None

    def unlock(self, key: str):
        """Unlock an item in the cache."""
        with timeout(seconds=10):
            with GetCacheLock(key):
                self.lockedMap[key] = False

    def lockAll(self):
        """Lock and evict every item in the cache."""
        with timeout(seconds=30):
            for key in self.contentMap:
                with GetCacheLock(key):
                    self.lockedMap[key] = True
                    self.contentMap[key] = None

    def unlockAll(self):
        """Unlock every item in the cache."""
        with timeout(seconds=30):
            for key in self.contentMap:
                with GetCacheLock(key):
                    self.lockedMap[key] = False

    def getLockedKeys(self) -> list[str]:
        """Return a list of all keys that are currently locked."""
        return [key for key, locked in self.lockedMap.items() if locked]

def lock_handler(func):
    @wraps(func)
    async def wrapper(ctx: InteractionContext, *args, **kwargs):
        try:
            await func(ctx, *args, **kwargs)
        except CacheItemLockedException:
            embed = Embed(title="This file is locked.",
                          description=("If you're seeing this message, the bot owner "
                                       "is probably making direct edits to a key game "
                                       "file. You have been prevented from issuing "
                                       "this command as a safety precaution. Please "
                                       "try again in a few minutes."))
            await ctx.send(content="",components=[],embeds=[embed])
    return wrapper

def autocomplete_lock_handler(func):
    @wraps(func)
    async def wrapper(ctx: AutocompleteContext):
        try:
            await func(ctx)
        except CacheItemLockedException:
            await ctx.send(choices=[{
                "name": "File locked for editing. Try again later.",
                "value": ""
            }])
    return wrapper
