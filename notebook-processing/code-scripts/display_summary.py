# Step 6: Display pipeline summary
if workflow_id and job_id:
    print_pipeline_summary(workflow_id, job_id)
else:
    print("\n⚠️ Pipeline incomplete - check previous steps for errors") 