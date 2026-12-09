<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import type { ModelOption } from '@/service/api/programs';
import type { MessageSchema } from '@/i18n';
import { DEFAULT_MODEL } from '../constants';

const props = defineProps<{ models: readonly ModelOption[]; model: string }>();
const emit = defineEmits<{ choose: [model: string] }>();

const { t } = useI18n<{ message: MessageSchema }>();

// The program's names for its models; its default is named in the page's language.
const items = computed(() =>
  props.models.map(option => ({
    label: option.id === DEFAULT_MODEL ? t('chat.modelDefault') : option.name,
    value: option.id
  }))
);

function onChoose(value: unknown): void {
  const chosen = props.models.find(option => option.id === value);
  if (chosen) emit('choose', chosen.id);
}
</script>

<template>
  <USelect
    data-test="model"
    class="w-40"
    size="sm"
    color="neutral"
    variant="ghost"
    icon="i-lucide-cpu"
    :aria-label="t('chat.modelLabel')"
    :items="items"
    :model-value="model"
    @update:model-value="onChoose"
  />
</template>
