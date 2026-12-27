# Everything else uses the stock libadwaita styles, so the window follows the
# system theme, accent color, and high contrast mode.
WINDOW_CSS = """
.trigger-pill {
  background: alpha(currentColor, 0.08);
  border-radius: 8px;
  padding: 4px 10px;
  font-weight: 700;
}

.replacement-editor {
  border-radius: 12px;
}

.replacement-editor textview,
.replacement-editor textview text {
  background: transparent;
}
"""
