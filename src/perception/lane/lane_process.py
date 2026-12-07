"""Process wrapper for lane keeping.

Follows the same shape as `src/hardware/camera/processCamera.py`: a WorkerProcess owns one thread,
and the thread does the work. Registering it in `main.py` is three lines.
"""

from src.perception.lane.lane_thread import threadLaneKeeping
from src.templates.workerprocess import WorkerProcess
from src.utils.messages.allMessages import serialCamera
from src.utils.messages.messageHandlerSubscriber import messageHandlerSubscriber


class processLaneKeeping(WorkerProcess):
    """Lane keeping process.

    Subscribes to `serialCamera`, the small (lores) stream: 512x270 is enough for white tape and
    costs a quarter of the processing of the main stream. Subscribing has a side effect that
    matters: the camera only captures a stream while somebody is subscribed to it.
    """

    def __init__(self, queueList, ready_event=None, debugging=False):
        self.queuesList = queueList
        self.debugging = debugging
        self.cameraSubscriber = messageHandlerSubscriber(queueList, serialCamera, "lastOnly", True)
        super(processLaneKeeping, self).__init__(queueList, ready_event)

    def _init_threads(self):
        self.threads.append(threadLaneKeeping(self.queuesList, self.cameraSubscriber))
