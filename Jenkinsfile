// Needs a Linux agent with python3 and a "Secret file" credential
// with the ID agile-bot-env that holds your filled-in .env file.
pipeline {
    agent any
    options { disableConcurrentBuilds() }
    triggers {
        pollSCM('H/5 * * * *')
        cron('TZ=Asia/Singapore\n0 9 * * 1-5')
    }
    stages {
        stage('Install') {
            steps { sh 'python3 -m venv .venv && .venv/bin/pip install -r requirements.txt' }
        }
        stage('Test') {
            steps { sh '.venv/bin/python -m pytest -v' }
        }
        stage('Post stand-up') {
            when { triggeredBy 'TimerTrigger' }
            steps {
                withCredentials([file(credentialsId: 'agile-bot-env', variable: 'ENV_FILE')]) {
                    sh '''
                        set +x
                        set -a; . "$ENV_FILE"; set +a
                        .venv/bin/python bot.py standup
                        .venv/bin/python bot.py updates
                    '''
                }
            }
        }
    }
}
