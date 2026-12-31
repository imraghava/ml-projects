CREATE OR REPLACE TABLE projects AS SELECT * FROM read_csv('projects.csv', header=true);
CREATE OR REPLACE TABLE loc AS SELECT * FROM read_csv('loc.csv', header=true);
CREATE OR REPLACE TABLE commits AS SELECT * FROM read_csv('commits.csv', header=true);
CREATE OR REPLACE TABLE planned AS SELECT * FROM read_csv('planned.csv', header=true);