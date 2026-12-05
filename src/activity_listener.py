
from queue import Queue, Empty
from datetime import datetime

from crewai.events import (
    BaseEventListener,
    AgentExecutionStartedEvent,
    AgentExecutionCompletedEvent,
    AgentExecutionErrorEvent,
)


# Thread-safe event queue
_activity_queue = Queue()


def publish_activity(
    event_type: str,
    agent: str,
    task: str,
    error: str = "",
):
    """Publish an agent activity event."""

    _activity_queue.put({
        "event_type": event_type,
        "agent": agent,
        "task": task,
        "error": error,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    })


class LeoActivityListener(BaseEventListener):
    """Listen to real CrewAI agent execution events."""

    def setup_listeners(self, crewai_event_bus):

        @crewai_event_bus.on(AgentExecutionStartedEvent)
        def on_agent_started(source, event):

            agent = event.agent.role

            task = (
                getattr(event.task, "name", None)
                or "Agent task"
            )

            publish_activity(
                event_type="started",
                agent=agent,
                task=task,
            )

        @crewai_event_bus.on(AgentExecutionCompletedEvent)
        def on_agent_completed(source, event):

            agent = event.agent.role

            task = (
                getattr(event.task, "name", None)
                or "Agent task"
            )

            publish_activity(
                event_type="completed",
                agent=agent,
                task=task,
            )

        @crewai_event_bus.on(AgentExecutionErrorEvent)
        def on_agent_error(source, event):

            agent = event.agent.role

            task = (
                getattr(event.task, "name", None)
                or "Agent task"
            )

            publish_activity(
                event_type="failed",
                agent=agent,
                task=task,
                error=str(event.error),
            )


# Register listener once when this module is imported.
leo_activity_listener = LeoActivityListener()


def clear_activity_events():
    """Clear old events before a new execution."""

    while True:
        try:
            _activity_queue.get_nowait()
        except Empty:
            break


def get_activity_event(timeout=0.2):
    """Get the next activity event."""

    try:
        return _activity_queue.get(timeout=timeout)
    except Empty:
        return None


def has_pending_activity_events() -> bool:
    """Check whether activity events are waiting."""

    return not _activity_queue.empty()
