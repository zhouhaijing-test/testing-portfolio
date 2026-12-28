// 每日定时回归：跑接口冒烟 + Modbus 用例 + 报表对账门禁，归档报告
pipeline {
    agent any

    triggers {
        cron('H 2 * * *')   // 每晚约 2 点跑一轮，次日早上看结果
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Unit & API Smoke') {
            steps {
                sh 'python3 -m unittest discover -s tools/tests -v'
                sh 'python3 -m unittest automation.test_api -v'
            }
        }

        stage('Report Reconcile Gate') {
            steps {
                // --strict：口径不一致时退出码 1，让流水线变红
                sh 'python3 docs/reconcile.py --strict'
            }
            post {
                always {
                    sh 'python3 docs/reconcile.py > docs/reconcile_report.txt || true'
                    archiveArtifacts artifacts: 'docs/reconcile_report.txt', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            echo "build ${env.BUILD_NUMBER} finished: ${currentBuild.currentResult}"
        }
    }
}
