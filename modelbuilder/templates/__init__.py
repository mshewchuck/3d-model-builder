from .ball_return import BallReturnTemplate
from .base import BuildResult, Param, Part, Template
from .curved_return import CurvedReturnTemplate
from .dial_magnet import DialMagnetTemplate
from .panel_magnet import PanelMagnetTemplate

TEMPLATES: list[Template] = [CurvedReturnTemplate(), BallReturnTemplate(), DialMagnetTemplate(), PanelMagnetTemplate()]

__all__ = ["TEMPLATES", "BallReturnTemplate", "CurvedReturnTemplate", "DialMagnetTemplate", "PanelMagnetTemplate", "BuildResult", "Param",
           "Part", "Template"]
