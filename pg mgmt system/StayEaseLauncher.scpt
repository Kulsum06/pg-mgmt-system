-- Stop any existing python process running on port 8000 to prevent conflicts
try
    do shell script "lsof -ti :8000 | xargs kill -9"
end try

-- Start the Flask application in the background
do shell script "/usr/bin/python3 /Users/rimpidas/Downloads/SATYA ELITE/web_app.py > /tmp/SATYA ELITE_server.log 2>&1 &"

-- Wait a second for the server to spin up
delay 1.5

-- Open the app using Chrome's native app wrapper mode (bypasses URL bar / Localhost display)
try
    do shell script "open -n -a 'Google Chrome' --args --app='http://127.0.0.1:8000'"
on error
    -- Fallback to Safari if Chrome is not installed
    do shell script "open 'http://127.0.0.1:8000'"
end try
