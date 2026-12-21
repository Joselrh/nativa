"""Contrato mínimo común; no asigna funciones exclusivas a modelos."""
from fastapi import HTTPException

class PendingAdapter:
    model_key = ''
    planned_identifier = ''

    def capabilities(self):
        return {'implemented': False, 'available': False, 'scope': 'thesis',
                'planned_identifier': self.planned_identifier,
                'verified_runtime_identifier': None,
                'supported_tasks': [], 'supported_inputs': [], 'task_assignment': 'pending_validation'}

    async def generate(self, payload):
        raise HTTPException(501, f'Módulo {self.model_key} reservado; inferencia pendiente de implementación y validación.')
