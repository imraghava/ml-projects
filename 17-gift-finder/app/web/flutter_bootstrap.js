{{flutter_js}}
{{flutter_build_config}}

// Load CanvasKit from this site instead of a CDN, so the app also works offline and in the Android app.
_flutter.loader.load({
  config: { canvasKitBaseUrl: "canvaskit/" },
});
