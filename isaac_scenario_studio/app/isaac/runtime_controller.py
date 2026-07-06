"""Future runtime command transport interface."""

from __future__ import annotations


class RuntimeController:
    """Interface for future live control of a running Isaac scenario."""

    def pause(self) -> None:
        """Pause the running scenario."""
        raise NotImplementedError("Runtime pause transport is not implemented yet.")

    def resume(self) -> None:
        """Resume the running scenario."""
        raise NotImplementedError("Runtime resume transport is not implemented yet.")

    def reset_scene(self) -> None:
        """Reset the running scenario scene."""
        raise NotImplementedError("Runtime reset transport is not implemented yet.")

    def stop(self) -> None:
        """Stop the running scenario."""
        raise NotImplementedError("Runtime stop transport is not implemented yet.")
