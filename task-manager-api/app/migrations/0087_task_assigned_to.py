from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0086_task_created_by'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='assigned_to',
            field=models.ForeignKey(
                'auth.User',
                null=True,
                blank=True,
                on_delete=models.SET_NULL,
                related_name='assigned_tasks',
            ),
        ),
    ]