"""Thread that turns camera notifications into LaneKeeping messages.

It does not touch the camera directly: the camera publishes a notification on the gateway
(`{"seq", "timestamp", "shm", "shape"}`) and the pixels are read from shared memory. That is the
zero-copy path described in `src/utils/sharedFrameBuffer.py`, and it is why this thread never
blocks the capture loop.
"""

from src.perception.lane.lane_component import LaneKeepingComponent
from src.templates.threadwithstop import ThreadWithStop
from src.utils.logConfig import get_logger
from src.utils.messages.allMessages import LaneKeeping
from src.utils.messages.messageHandlerSender import messageHandlerSender
from src.utils.sharedFrameBuffer import NotifiedFrameReader


class threadLaneKeeping(ThreadWithStop):
    """Consumes one camera stream, publishes the lane offset at a fixed rate."""

    def __init__(self, queuesList, cameraSubscriber, pause=0.005):
        super(threadLaneKeeping, self).__init__(pause=pause)
        self.cameraSubscriber = cameraSubscriber
        self.frameReader = NotifiedFrameReader()
        self.laneSender = messageHandlerSender(queuesList, LaneKeeping)
        self.component = LaneKeepingComponent(sender=self.laneSender)
        self.logger = get_logger("Lane Keeping")
        self._frames = 0
        self._sent = 0
        self._lastValue = None

    def thread_work(self):
        # 1. has the camera announced a new frame?
        notification = self.cameraSubscriber.receive()
        if notification is None:
            return

        # 2. read those pixels from shared memory (returns None if already consumed)
        result = self.frameReader.read(notification)
        if result is None:
            return
        frame, _timestamp, _seq = result

        # 3. detect, smooth, gate and publish (see LaneKeepingComponent)
        outcome = self.component.process(frame)
        self._frames += 1
        if outcome["sent"]:
            self._sent += 1
            self._lastValue = outcome["value"]

        if self._frames % 100 == 0:
            self.logger.info(
                "lane: %d frames, %d published, last offset %s",
                self._frames,
                self._sent,
                self._lastValue,
            )

    def stop(self):
        self.frameReader.close()
        super(threadLaneKeeping, self).stop()
