import datetime
import logging

import six

from edera.exceptions import ExcusableMasterSlaveInvocationError
from edera.exceptions import MasterSlaveInvocationError
from edera.helpers import CurrentException
from edera.helpers import Factory
from edera.invoker import Invoker
from edera.routine import deferrable
from edera.routine import routine


class MasterSlaveInvoker(Factory[Invoker]):
    """
    A generic master-slave invoker.

    Runs several functions in parallel in separate workers and waits for them to finish.
    The master interrupts workers by raising a flag (if needed).
    The worker class and the flag class should be passed as a cargo.

    This invoker is interruptible.

    Attributes:
        actions (Mapping[String, Callable[[], Any]]) - the action functions
        interruption_timeout (TimeDelta) - time to wait for the actions to finish
                after being interrupted

    Constants:
        _SINGLE_JOIN_ATTEMPT_TIMEOUT (TimeDelta) - time to wait for each join attempt

    See also:
        $Factory
        $Worker
    """

    _SINGLE_JOIN_ATTEMPT_TIMEOUT = datetime.timedelta(milliseconds=250)

    def __init__(self, actions, interruption_timeout=datetime.timedelta(minutes=1)):
        """
        Args:
            actions (Mapping[String, Callable[[], Any]]) - a named set of functions to call
            interruption_timeout (TimeDelta) - time to wait for the functions to finish
                    after being interrupted
                Default is 1 minute.

        After $interruption_timeout since the moment $invoke was interrupted the invoker
        will kill all its slave workers.
        It's a violent procedure, so make sure you interrupt every non-$Routine action on your own
        in order to stop gracefully.

        See also:
            $Routine
        """
        self.actions = actions
        self.interruption_timeout = interruption_timeout

    @classmethod
    def replicate(
            cls, action, count, prefix="W-", interruption_timeout=datetime.timedelta(minutes=1)):
        """
        Replicate the same action multiple times and run in parallel.

        Args:
            action (Callable[[], Any]) - an action function to replicate
            count (Integer) - the number of workers
            prefix (String) - a prefix string used to form the name of the workers
                Default is "W-".
            interruption_timeout (TimeDelta) - time to wait for the functions to finish
                    after being interrupted
                Default is 1 minute.

        Returns:
            MasterSlaveInvoker
        """
        actions = {("%s%d" % (prefix, index + 1)): action for index in range(count)}
        return cls(actions, interruption_timeout=interruption_timeout)
