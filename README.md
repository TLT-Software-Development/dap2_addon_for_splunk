# Canvas DAP2 Add-on for Splunk
(splunkbase.splunk.com/app/7088)

Splunk Add-on that uses Canvas Data 2 API to get data snapshots and incremental data of Canvas Data Access Platform 2 (DAP2). 

Downloads files locally to a configured base folder for Splunk Enterprise to monitor and index by using props.conf and transforms.conf

The overall task of the Python code is to take configurations from the Inputs UI of the Add-on, then run the selected Node.js script and log CLI outputs.

Node.js code takes arguments from the Inputs UI. And uses REST API to get data from the Canvas Data API endpoint and then saves them to the local directory. 


Scripts that handle snapshot and incremental retrievals of Canvas Data 2 respectively. 

Each run of the snapshots retrieval script creates a new subfolder named 'snapshots-<timestamp>', 

while runs of the incrementals retrieval script create a subfolder named 'incrementals-<timestamp>'. 


The Incrementals script includes logic for finding the most recent file/s retrieved in previous runs for each particular table (it traverses folders previously created as it searches), extracting the timestamp of those files, and using those timestamps as the 'since' value in the next incremental retrieval of each table.



## Set-Up Instructions 

### Requirements:

Splunk Enterprise 8.1.x, 8.2.x, 9.0.x or later. Since version 2.0.0 the add-on runs its node.js scripts with its own bundled Node.js binary (Splunk no longer provides node), so the add-on must be packaged with that binary (see "Bundled Node.js" below).

Disk space for the data to download from the Canvas Data Access Platform 2 (DAP2).  (Data size may change depending on the Canvas data size.)



### Step 1: Upload and Install

Please log in to Splunkbase then download the add-on from Splunkbase. If you don’t have a Splunkbase account, please create one.

(Alternatively, you can use the “+ Find More Apps” section of Splunk Enterprise to find this add-on and install it.)


Go to Manage Apps, and click Install app from file, then upload your “dap2_addon_for_splunk-2.X.X.tar.gz” file by clicking Choose file then Upload buttons.

#### Bundled Node.js

`bin/dap2_input.py` runs the node.js scripts with the Node.js binary bundled in the add-on, picked by platform:

    - Linux x86_64: linux_x86_64/bin/node
    - Linux aarch64: linux_aarch64/bin/node
    - Windows: windows_x86_64/bin/node.exe

The binaries are not kept in this git repository (the Linux x86_64 one is about 126 MB, more than GitHub allows). Before packaging the add-on, download the Node.js release for each platform you need from https://nodejs.org/download/release/ and copy its `node` binary to the folder above. The add-on deployed at Northwestern bundles Node.js v24.19.0 for Linux x86_64 (the `bin/node` file of the `node-v24.19.0-linux-x64` release; the deployed binary's SHA-256 is `bc17c508ffeed0ec622934f9b7fa72f8e78da65350e63c3eceb56fa688aa5e12`). The node version in use is shown in each run's START line in dap2.log.



### Step 2: Create an Input

Add an account under the Configuration tab, then create an input from the Inputs tab.

Please set an Interval to and select the Script to run and fill required details then click the Add button.

Changing the Status of the input will run the selected node.js (Snapshots or Incrementals) code each time.

Please see the files downloaded under the download directory. 

(Before you set the add-on, please be sure the download directory exists. Because the add-on will not create a download directory.)


Types of Inputs: 


Name: A unique name for the data input.

Interval: Interval of the data input, in seconds or Cron schedule.

Script: DAP2 Node.js script to use. (Snapshots or Incrementals)

dap_URL: DAP2 URL Endpoint that the add-on will use for REST API calls.

Account to use: Add-on account to use for this input. (Created under the Configuration tab.)

CD2ClientID: DAP2 Client ID for the REST API authentication.

CD2Secret: DAP2 Client Secret for the REST API authentication.

SleepMilliseconds: Number of milliseconds to wait while polling for job status.

MaxSimultaneousQueries: Controls the number of retrieval jobs -one per table- that are created simultaneously.

TopFolder: Download folder full path. (Please be sure the path exists.)



### Step 3: Monitoring.

If you see the files downloaded under the download directory. Please configure the instance to monitor directories for data.

The Splunk platform monitors and assigns a distinct Splunk source type to every CD2 table retrieved. (By using props.conf and transforms.conf)

Please click Add Data, then Files & Directories. Then please click the “+Add new” button. 


Note: Please set the “File or Directory” as the same as the directory set in the Input configuration.

Please select App Context as DAP2 Add-on for Splunk. Review the configuration, then press the “Submit” button.



### Step 0: Troubleshooting.

To see node.js CLI outputs, please check ../var/log/splunk/dap2.log file for Python logs please see ../var/log/splunk/dap2_input.log

The code that runs node.js is ../etc/apps/dap2_addon_for_splunk/bin/dap2_input.py (function collect_events). If the bundled Node.js binary is missing or the platform is not supported, the error is logged in dap2_input.log.

The node.js output is written to dap2.log while each script runs. Every line starts with its time (ISO format, UTC), and each run starts with a line such as `=== allIncrementals-beta.js run START (pid 1234, node v24.11.0) ===` and ends with a line such as `=== allIncrementals-beta.js run END (pid 1234, exit code 0, duration 00:42:10) ===`. dap2_input.log also records when each run starts and its exit code. Errors are logged in a short form, which never includes credentials or auth tokens.

#### Rate limits (429 Too Many Requests)

All DAP API requests made by the node.js scripts go through bin/DAP-nodescripts-beta-main/dapClient.js, which coordinates them across all the tables being retrieved at the same time. When DAP answers with a 429 error, ALL requests are paused for the time given in the response's Retry-After header, and the request is then retried. Each pause is logged in dap2.log with a `[DAP RATE]` prefix, and a `DAP request summary` line is logged at the end of each run. The following optional settings can be added to bin/DAP-nodescripts-beta-main/.env (create it from .env.example; .env is not kept in git, and must never hold credentials, which come from the add-on's Inputs UI):

    - dap_maxConcurrentRequests = 10 (maximum number of DAP API requests in flight at any one time)
    - dap_minRequestSpacingMs = 500 (minimum number of milliseconds between consecutive DAP API requests)
    - dap_maxRateLimitRetries = 8 (number of times a rate-limited request is retried before giving up)
    - dap_fallbackRetryAfterMs = 30000 (pause used, doubling on each retry, when a 429 comes without a Retry-After header)
    - dap_maxRetryAfterMs = 300000 (upper limit for any single pause)
    - RATE_LIMIT_DEBUG = true (logs each rate-limit pause)

Note that this coordination happens within a single run of a script: avoid scheduling snapshot and incremental inputs so that they run at the same time.

#### Tests

The tests run the node.js scripts against a local mock DAP server (no requests are sent to DAP). From bin/DAP-nodescripts-beta-main, type:

    npm test



#### Note: This add-on is not Splunk supported. Please reach out to professional services if professional help is needed.


##### Created by using UCC Framework. [Apache-2.0 license]

https://github.com/splunk/addonfactory-ucc-generator



##### Python code is developed by Gurkan Gokdemir (ggokdemir@splunk.com) [Apache-2.0 license]



##### Node.js code (dap2-nodescripts-beta) developed and owned by @pgoldweic (Patricia Goldweic) [Apache-2.0 license]

https://github.com/pgoldweic/DAP-nodescripts-beta


Kudos to Northwestern University for their contributions! 
(Patricia Goldweic pgoldweic@northwestern.edu & Frank Wayne frank.wayne@northwestern.edu)

For Feedback: 
(Splunk App Dev Assistance) https://docs.google.com/forms/d/e/1FAIpQLSc-m8TTebZd_Sw6Jj7DDAjum1ojeVlXgH7WsF_V94GbSJlq2A/viewform



