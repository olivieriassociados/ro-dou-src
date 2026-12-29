## Notificação de erros na execução das DAGs

É importante recordar que o Ro-DOU permite o envio de mensagens via Slack quando ocorre alguma falha na execução da DAG no Apache Airflow. Para usar essa funcionalidade, efetue as seguintes configurações:

1. Criar um app no Slack, ativar a opção [Incoming Webhooks](https://api.slack.com/messaging/webhooks) e gerar um webhook para o canal que receberá as mensagens.

2. Criar uma conexão no Apache Airflow com a seguinte configuração:

  * `Connection Id` = `slack_notify_rodou_dagrun`
  * `Connection Type` = `Slack Incoming Webhook`
  * `Slack Webhook Endpoint` = `hooks.slack.com/services`
  * `Webhook Token` = `parte da URL do webhook após "/services/", no formato T000/B000/XXX`

O canal é definido na criação do webhook, portanto não precisa ser informado na conexão.
