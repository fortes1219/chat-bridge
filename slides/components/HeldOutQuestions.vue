<script setup lang="ts">
import type { Locale } from '../effects/data.ts'
import { heldOutQuestions } from '../effects/held-out-questions.ts'

defineProps<{ locale: Locale; step: number }>()

const labels = {
  'zh-TW': { test: '要檢查的能力', question: '題目', topic: '查找對象', condition: '時間、指標與作答要求' },
  en: { test: 'What it tests', question: 'Question', topic: 'Search targets', condition: 'Time, metrics and answer requirements' },
}
</script>

<template>
  <figure class="diagram held-out-questions" :data-step="step">
    <table>
      <thead>
        <tr>
          <th scope="col">{{ labels[locale].test }}</th>
          <th scope="col">{{ labels[locale].question }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="question in heldOutQuestions" :key="question.id">
          <th scope="row">{{ question.label[locale] }}</th>
          <td>
            <template v-for="(part, index) in question.parts[locale]" :key="index">
              <template v-if="typeof part === 'string'">{{ part }}</template>
              <mark v-else :data-kind="part.kind">{{ part.text }}</mark>
            </template>
          </td>
        </tr>
      </tbody>
    </table>
    <figcaption class="held-out-legend" :aria-hidden="step === 0">
      <mark data-kind="topic">{{ labels[locale].topic }}</mark>
      <mark data-kind="condition">{{ labels[locale].condition }}</mark>
    </figcaption>
  </figure>
</template>
