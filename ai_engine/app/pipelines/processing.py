from __future__ import annotations

from app.backend_client.client import BackendClient
from app.detectors.engine import InferenceEngine
from app.models.events import AIEvent
from app.models.frame import FramePacket
from app.tracking.manager import TrackingManager
from app.zones.manager import ZoneManager


class ProcessingPipeline:
    def __init__(
        self,
        inference_engine: InferenceEngine,
        tracking_manager: TrackingManager,
        zone_manager: ZoneManager,
        backend_client: BackendClient,
    ) -> None:
        self.inference_engine = inference_engine
        self.tracking_manager = tracking_manager
        self.zone_manager = zone_manager
        self.backend_client = backend_client

    async def process(self, packet: FramePacket) -> AIEvent | None:
        detections = await self.inference_engine.run(packet.frame)
        tracks = await self.tracking_manager.track(detections)
        zone_hits = self.zone_manager.evaluate(packet.camera_id, tracks)

        if not zone_hits:
            return None

        event = AIEvent(
            camera_id=packet.camera_id,
            event_type="zone_detection",
            payload={
                "frame_id": packet.frame_id,
                "tracks": [track.track_id for track in tracks],
                "zone_hits": zone_hits,
            },
        )
        await self.backend_client.post_detections(event.model_dump(mode="json"))
        return event
