"""An answer that is built once and handed to everyone who asks while it still holds.

The watch page is open to the network, and its two big answers (the state and the map) take a moment under the game's
lock each time they are built. With this they are built once for each change of the game, however many pages or
strangers ask, and one after the other, never side by side."""

import threading, time


class Kept:
    """`make()` gives the answer and `key()` what it depends on: a new key means a new answer. `age`: seconds after
    which it is built anew in any case, for what changes without the key (the clock in the state). `least`: seconds
    between two builds at the least, so that whoever makes the key change fast (pages that come and go) cannot make the
    game build without end; the one who asks then waits that moment. Whoever asks gets an answer at least as new as the
    key they came with."""

    def __init__(self, make, key, age=None, least=0.0):
        self.make, self.key, self.age, self.least = make, key, age, least
        self.lock = threading.Lock()
        self.body, self.k, self.at = None, None, 0.0

    def __call__(self):
        with self.lock:
            k, now = self.key(), time.monotonic()  # the key first: what is built after it is never older than it
            if self.body is None or k != self.k or (self.age is not None and now - self.at >= self.age):
                if self.body is not None and now - self.at < self.least:
                    time.sleep(self.least - (now - self.at))
                    k, now = self.key(), time.monotonic()
                self.body = self.make()
                self.k, self.at = k, now
            return self.body
