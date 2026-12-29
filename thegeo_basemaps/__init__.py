"""Entry point for the Basi Cartografiche Italia QGIS plugin."""


def classFactory(iface):
    from .plugin import BasiCartograficheItaliaPlugin

    return BasiCartograficheItaliaPlugin(iface)
