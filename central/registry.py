from .adapters.gpt import GPTAdapter
from .adapters.flan_t5 import FlanT5Adapter
from .adapters.llama import LlamaAdapter

THESIS_ADAPTERS = {'gpt': GPTAdapter(), 'flan-t5': FlanT5Adapter(), 'llama': LlamaAdapter()}
# Funciones de la solución (sección 4.2); no reparto de responsabilidades por modelo.
FUNCTIONS = {
    'describe': {'id': 'F1', 'priority': 'primary', 'status': 'implemented_quality_pending'},
    'labels': {'id': 'F2', 'priority': 'primary', 'status': 'pending'},
    'navigation': {'id': 'F3', 'priority': 'primary', 'status': 'pending'},
    'forms': {'id': 'F4', 'priority': 'primary', 'status': 'pending'},
    'explain': {'id': 'F5', 'priority': 'complementary', 'status': 'implemented_quality_pending'},
    'summarize': {'id': 'F6', 'priority': 'complementary', 'status': 'implemented_quality_pending'},
}
