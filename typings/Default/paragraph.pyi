# Type stub for Sublime Text's built-in Default/paragraph.py, so pyright can
# resolve `from Default.paragraph import expand_to_paragraph`.
# Only what SQLTools uses is declared here.
import sublime

def expand_to_paragraph(view: sublime.View, tp: int) -> sublime.Region: ...
