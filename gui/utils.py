def replace_sidebar(current_view, new_sidebar):
    old_sidebar = current_view.sidebar
    current_view.main_layout.replaceWidget(old_sidebar, new_sidebar)
    old_sidebar.deleteLater()
    current_view.sidebar = new_sidebar

def replace_life_view(current_view, new_view):
    old_life_view = current_view.life_view
    current_view.main_layout.replaceWidget(old_life_view, new_view)
    old_life_view.deleteLater()
    current_view.life_view = new_view