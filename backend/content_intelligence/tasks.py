from celery import shared_task
from content_intelligence.services.analysis_orchestrator import execute_content_analysis


@shared_task(name='content_intelligence.tasks.run_content_analysis_task')
def run_content_analysis_task(
    analysis_id: int,
    page_ids=None,
    max_pages: int = 12,
    run_plagiarism: bool = True,
):
    execute_content_analysis(
        analysis_id=analysis_id,
        page_ids=page_ids,
        max_pages=max_pages,
        run_plagiarism=run_plagiarism,
    )
    return {'analysis_id': analysis_id, 'status': 'completed'}
