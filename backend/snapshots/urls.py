from django.urls import path
from .views import (
    SavedSnapshotListView,
    SnapshotDetailView,
    SnapshotHtmlContentView,
    SnapshotMetadataView,
    SnapshotViewerView,
    ToggleSaveSnapshotView,
)

urlpatterns = [
    path('saved/', SavedSnapshotListView.as_view(), name='saved-snapshots'),
    path('<int:pk>/', SnapshotDetailView.as_view(), name='snapshot-detail'),
    path('<int:pk>/metadata/', SnapshotMetadataView.as_view(), name='snapshot-metadata'),
    path('<int:pk>/viewer/', SnapshotViewerView.as_view(), name='snapshot-viewer'),
    path('<int:pk>/html/', SnapshotHtmlContentView.as_view(), name='snapshot-html'),
    path('<int:pk>/save/', ToggleSaveSnapshotView.as_view(), name='snapshot-save'),
]
