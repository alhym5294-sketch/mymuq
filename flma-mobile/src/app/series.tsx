import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, FlatList, StyleSheet, Text } from 'react-native';
import { api, type Paginated, type Series } from '@/lib/api';
import { colors, MediaCard } from '@/components/MediaCard';

export default function SeriesScreen() {
  const [data, setData] = useState<Paginated<Series> | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      setData(await api.series());
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  if (loading) return <ActivityIndicator color={colors.accent} style={{ flex: 1 }} />;

  return (
    <FlatList
      style={{ flex: 1, backgroundColor: colors.bg }}
      contentContainerStyle={{ padding: 16, gap: 14 }}
      numColumns={2}
      keyExtractor={i => String(i.id)}
      data={data?.results ?? []}
      renderItem={({ item }) => <MediaCard item={item} kind="series" />}
      ListEmptyComponent={<Text style={styles.empty}>لا توجد مسلسلات</Text>}
    />
  );
}

const styles = StyleSheet.create({
  empty: { color: colors.muted, textAlign: 'center', marginTop: 60 },
});
