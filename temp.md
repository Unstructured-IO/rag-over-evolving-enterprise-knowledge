🔍 Starting verification process...
⏳ This will monitor job progress and display results when complete
------------------------------------------------------------
📋 Using job_id from main pipeline: a8c51fee-2b0b-400e-a665-7d0982868bd5
🔍 Starting verification process...
⏳ Polling job status until completion...
⏳ Monitoring Image Processing job status...
INFO: HTTP Request: GET https://platform.unstructuredapp.io/api/v1/jobs/a8c51fee-2b0b-400e-a665-7d0982868bd5 "HTTP/1.1 200 OK"
⏳ Image Processing job status: JobStatus.SCHEDULED
INFO: HTTP Request: GET https://platform.unstructuredapp.io/api/v1/jobs/a8c51fee-2b0b-400e-a665-7d0982868bd5 "HTTP/1.1 200 OK"
⏳ Image Processing job status: JobStatus.IN_PROGRESS
INFO: HTTP Request: GET https://platform.unstructuredapp.io/api/v1/jobs/a8c51fee-2b0b-400e-a665-7d0982868bd5 "HTTP/1.1 200 OK"
⏳ Image Processing job status: JobStatus.IN_PROGRESS
INFO: HTTP Request: GET https://platform.unstructuredapp.io/api/v1/jobs/a8c51fee-2b0b-400e-a665-7d0982868bd5 "HTTP/1.1 200 OK"
✅ Image Processing job completed successfully!

🔍 Job completed successfully! Verifying processed results...
--------------------------------------------------
INFO: HEAD https://2371b9a1d2ad40c590fd1e22652a8236.us-central1.gcp.cloud.es.io:443/image-pipeline [status:200 duration:0.281s]
INFO: POST https://2371b9a1d2ad40c590fd1e22652a8236.us-central1.gcp.cloud.es.io:443/image-pipeline/_count [status:200 duration:0.050s]
INFO: POST https://2371b9a1d2ad40c590fd1e22652a8236.us-central1.gcp.cloud.es.io:443/image-pipeline/_search [status:200 duration:0.154s]
📊 Total processed documents: 76

📊 Document Type Statistics:
----------------------------------------
  CompositeElement: 63 documents
  TableChunk: 12 documents
  Table: 1 documents
----------------------------------------
INFO: POST https://2371b9a1d2ad40c590fd1e22652a8236.us-central1.gcp.cloud.es.io:443/image-pipeline/_count [status:200 duration:0.047s]
INFO: POST https://2371b9a1d2ad40c590fd1e22652a8236.us-central1.gcp.cloud.es.io:443/image-pipeline/_search [status:200 duration:0.197s]
🔗 CompositeElement documents with orig_elements: 63

📋 Retrieving 5 random CompositeElement records with orig_elements:
============================================================

==================== COMPOSITE RECORD 1 ====================
❌ Error verifying results: 'str' object has no attribute 'get'
💡 This is normal if workflow is still processing or if there is a connection issue.