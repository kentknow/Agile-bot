// Needs python3 on the Jenkins machine (see jenkins/Dockerfile) and a
// "Secret file" credential with the ID agile-bot-env holding your .env file.
pipeline {
    agent any
    options { disableConcurrentBuilds() }
    parameters {
        booleanParam(name: 'POST_NOW', defaultValue: false,
                     description: 'Post to Webex in this build')
    }
    triggers {
        pollSCM('H/5 * * * *')
        cron('TZ=Asia/Singapore\n0 9 * * *')
    }
    stages {
        stage('Install') {
            steps { sh 'python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt' }
        }
        stage('Test') {
            steps { sh '.venv/bin/python -m pytest -v' }
        }
        stage('Post to Webex') {
            when {
                anyOf {
                    triggeredBy 'TimerTrigger'
                    expression { return params.POST_NOW }
                }
            }
            environment { NETCONF_HOST = 'host.docker.internal' }
            steps {
                withCredentials([file(credentialsId: 'agile-bot-env', variable: 'ENV_FILE')]) {
                    sh '''
                        trap 'rm -f .env' EXIT
                        cp -f "$ENV_FILE" .env
                        .venv/bin/python bot.py standup
                        .venv/bin/python bot.py updates
                    '''
                }
            }
        }
    }
}
