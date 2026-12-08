"""
Font configuration for all plotting scripts.
Modify values here to change font sizes globally across all plots.
"""

# Main title font size
TITLE_FONTSIZE = 10
TITLE_FONTWEIGHT = 'semibold'

# Axis labels (xlabel, ylabel)
LABEL_FONTSIZE = 16

# Axis tick labels
TICK_FONTSIZE = 16

# Legend font size
LEGEND_FONTSIZE = 12

# Text annotations (bar labels, etc.)
ANNOTATION_FONTSIZE = 10

# Subtitle or secondary title
SUBTITLE_FONTSIZE = 14


def apply_title(ax, title, fontsize=TITLE_FONTSIZE, fontweight=TITLE_FONTWEIGHT):
    """Apply title with configured font size."""
    return ax.set_title(title, fontsize=fontsize, fontweight=fontweight)


def apply_xlabel(ax, label, fontsize=LABEL_FONTSIZE):
    """Apply x-axis label with configured font size."""
    return ax.set_xlabel(label, fontsize=fontsize)


def apply_ylabel(ax, label, fontsize=LABEL_FONTSIZE):
    """Apply y-axis label with configured font size."""
    return ax.set_ylabel(label, fontsize=fontsize)


def apply_legend(ax, fontsize=LEGEND_FONTSIZE, **kwargs):
    """Apply legend with configured font size."""
    return ax.legend(fontsize=fontsize, **kwargs)


def apply_tick_labels(ax, fontsize=TICK_FONTSIZE):
    """Apply font size to axis tick labels."""
    ax.tick_params(axis='both', which='major', labelsize=fontsize)
    return ax


def apply_annotation(text, x, y, fontsize=ANNOTATION_FONTSIZE, **kwargs):
    """Helper for annotating plots with configured font size."""
    return {'text': text, 'x': y, 'fontsize': fontsize, **kwargs}


# Convenience function to apply all formatting at once
def configure_axes(ax, title=None, xlabel=None, ylabel=None, 
                   legend=False, legend_kwargs=None):
    """
    Configure all text elements of an axes object with font_config settings.
    
    Args:
        ax: matplotlib axes object
        title: title string (or None to skip)
        xlabel: x-axis label (or None to skip)
        ylabel: y-axis label (or None to skip)
        legend: whether to add a legend
        legend_kwargs: additional kwargs to pass to legend()
    """
    if title:
        apply_title(ax, title)
    if xlabel:
        apply_xlabel(ax, xlabel)
    if ylabel:
        apply_ylabel(ax, ylabel)
    if legend:
        legend_kw = legend_kwargs or {}
        apply_legend(ax, **legend_kw)
    apply_tick_labels(ax)
    return ax


# Optional: Different size presets for different plot types
SIZES = {
    'small': {
        'title': 12,
        'label': 10,
        'tick': 9,
        'legend': 11,
        'annotation': 11,
    },
    'medium': {
        'title': 14,
        'label': 12,
        'tick': 11,
        'legend': 13,
        'annotation': 13,
    },
    'large': {
        'title': 16,
        'label': 14,
        'tick': 12,
        'legend': 14,
        'annotation': 14,
    },
}
