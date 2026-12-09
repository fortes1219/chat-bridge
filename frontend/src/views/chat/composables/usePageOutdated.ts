import { computed, onBeforeUnmount, onMounted, ref, watch, type ComputedRef } from 'vue';
import { usePageBuildQuery } from '@/queries/use-page-build-query';
import type { PageBuild } from '@/service/api/page';
import { getSocketHub, type SocketHub, type SocketLike } from '@/service/socket/manager';

export interface UsePageOutdated {
  /** The service now serves another build than the one this page was loaded with. */
  outdated: ComputedRef<boolean>;
  reload(): void;
}

/**
 * Whether this page is older than the service. The build read first is the page's own; it is read
 * again each time the connection to the service comes back after a drop, which is when a restarted
 * service is reached again. The page is never reloaded behind the person's back: the person is told,
 * and reloads when they choose (as Mattermost's web app does with its build hash).
 */
export function usePageOutdated(hub: SocketHub = getSocketHub()): UsePageOutdated {
  const query = usePageBuildQuery();
  // Undefined until the first read; a service that cannot tell its build sends null.
  const loadedWith = ref<PageBuild | undefined>(undefined);
  watch(
    query.data,
    build => {
      if (loadedWith.value === undefined && build !== undefined) loadedWith.value = build;
    },
    { immediate: true }
  );
  const outdated = computed(() => {
    const now = query.data.value;
    return typeof loadedWith.value === 'string' && typeof now === 'string' && now !== loadedWith.value;
  });

  let socket: SocketLike | null = null;
  let dropped = false;
  const onDisconnect = (): void => {
    dropped = true;
  };
  const onConnect = (): void => {
    if (!dropped) return;
    dropped = false;
    void query.refetch();
  };

  // The connection is shared with the strategy view; taking it here keeps it while the chat shows.
  onMounted(() => {
    socket = hub.acquire();
    socket.on('disconnect', onDisconnect);
    socket.on('connect', onConnect);
  });

  onBeforeUnmount(() => {
    if (socket === null) return;
    socket.off('disconnect', onDisconnect);
    socket.off('connect', onConnect);
    socket = null;
    hub.release();
  });

  return { outdated, reload: () => window.location.reload() };
}
