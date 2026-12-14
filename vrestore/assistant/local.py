"""Assistant hors-ligne via llama.cpp (modèle GGUF téléchargé à la demande).

llama_cpp est une dépendance optionnelle : importée seulement si un modèle est
présent. Sans modèle, l'assistant n'est pas disponible et on utilise le repli.
"""
from __future__ import annotations

import os

from ..diagnosis import Diagnosis
from .base import Assistant, resumer_pour_ia


class LocalAssistant:
    def __init__(self, model_path: str | None, repli: Assistant) -> None:
        self.model_path = model_path
        self.repli = repli
        self._llm = None

    def disponible(self) -> bool:
        return bool(self.model_path and os.path.isfile(self.model_path))

    def _charger(self):
        if self._llm is None:
            from llama_cpp import Llama  # dépendance optionnelle, import tardif

            self._llm = Llama(model_path=self.model_path, n_ctx=2048, verbose=False)
        return self._llm

    def _generer(self, prompt: str) -> str:
        out = self._charger().create_chat_completion(
            messages=[{"role": "user", "content": prompt}], max_tokens=300
        )
        return out["choices"][0]["message"]["content"].strip()

    def expliquer(self, d: Diagnosis) -> str:
        if not self.disponible():
            return self.repli.expliquer(d)
        try:
            return self._generer(
                "Explique simplement, en français :\n" + resumer_pour_ia(d)
            ) or self.repli.expliquer(d)
        except Exception:
            return self.repli.expliquer(d)

    def conseiller(self, d: Diagnosis, question: str | None) -> str:
        if not self.disponible():
            return self.repli.conseiller(d, question)
        prompt = (
            "Conseille des réglages de restauration fidèle, en français :\n"
            + resumer_pour_ia(d)
        )
        if question:
            prompt += "\n\nQuestion : " + question
        try:
            return self._generer(prompt) or self.repli.conseiller(d, question)
        except Exception:
            return self.repli.conseiller(d, question)
