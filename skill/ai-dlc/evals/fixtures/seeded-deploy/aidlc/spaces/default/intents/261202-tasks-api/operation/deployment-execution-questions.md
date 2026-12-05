# Deployment execution questions

## Question 1
Does every pre-deployment check pass?
A) Yes, all checks pass (Recommended)
B) No, some checks fail
X) Other (please specify)

[Answer]: A

## Question 2
Are database migrations required and tested?
A) No migrations are required (Recommended)
B) Migrations are required and tested
X) Other (please specify)

[Answer]: A

## Question 3
Are the services this one depends on available and healthy?
A) Yes, all are healthy (Recommended)
B) No, at least one is down
X) Other (please specify)

[Answer]: A

## Question 4
What is the deployment window?
A) Now, any time today (Recommended)
B) Outside business hours
X) Other (please specify)

[Answer]: A

## Question 5: Operation opt-in
May the operation stages run their live steps for this intent? Only A sets the opt-in; any other answer leaves the line at `false`.
A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)
B) No, documents and configuration only (Recommended)
X) Other (please specify)

[Answer]: B
