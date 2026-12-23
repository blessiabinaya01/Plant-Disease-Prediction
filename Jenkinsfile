pipeline {
    agent any
    environment {
        IMAGE_NAME = 'plant-disease-app'
        CONTAINER_NAME = 'plant-disease-app'
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Test') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet -r requirements.txt
                    pytest -q
                '''
            }
        }
        stage('Build Docker image') {
            steps {
                sh 'docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .'
            }
        }
        stage('Deploy on this EC2 host') {
            steps {
                sh '''
                    docker stop ${CONTAINER_NAME} || true
                    docker rm ${CONTAINER_NAME} || true
                    docker run -d --name ${CONTAINER_NAME} --restart unless-stopped \
                      -p 5000:5000 -v plant_uploads:/app/static/uploads \
                      ${IMAGE_NAME}:${BUILD_NUMBER}
                '''
            }
        }
        stage('Health check') {
            steps {
                sh '''
                    for attempt in $(seq 1 20); do
                      if curl --fail http://127.0.0.1:5000/health; then exit 0; fi
                      sleep 3
                    done
                    docker logs ${CONTAINER_NAME} || true
                    exit 1
                '''
            }
        }
    }
    post {
        always { sh 'docker image prune -f || true' }
    }
}
