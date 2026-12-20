import React, { useEffect, useState } from 'react';
import { ActivityIndicator, Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import { api, type Movie } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { colors } from '@/components/MediaCard';

export default function MovieDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const [movie, setMovie] = useState<Movie | null>(null);
  const [loading, setLoading] = useState(true);
  const [fav, setFav] = useState<'idle' | 'loading' | 'done'>('idle');

  useEffect(() => {
    api.movie(Number(id)).then(setMovie).finally(() => setLoading(false));
  }, [id]);

  const toggleFavorite = async () => {
    if (!user) return;
    setFav('loading');
    try {
      await api.favoriteMovie(Number(id));
      setFav('done');
    } finally {
      setTimeout(() => setFav('idle'), 1500);
    }
  };

  if (loading) return <ActivityIndicator color={colors.accent} style={{ flex: 1 }} />;
  if (!movie) return <Text style={styles.empty}>الفيلم غير موجود</Text>;

  return (
    <ScrollView style={{ flex: 1, backgroundColor: colors.bg }} contentContainerStyle={{ padding: 16 }}>
      {movie.backdrop_url || movie.poster_url ? (
        <Image source={{ uri: movie.backdrop_url || movie.poster_url! }} style={styles.hero} resizeMode="cover" />
      ) : null}
      <Text style={styles.title}>{movie.title_ar || movie.title}</Text>
      <Text style={styles.sub}>{movie.title}</Text>
      <Text style={styles.meta}>
        📅 {movie.release_year || '—'} · ⭐ {movie.rating || '—'}
        {movie.duration ? ` · ⏱ ${movie.duration} د` : ''}
      </Text>
      <Text style={styles.meta}>🎬 {movie.director_ar || movie.director || '—'}</Text>
      <Text style={styles.genres}>
        {(movie.genres || []).map(g => g.name_ar || g.name).join(' · ')}
      </Text>
      <Text style={styles.desc}>{movie.description_ar || movie.description || ''}</Text>

      {movie.video_url ? (
        <Text style={styles.video}>▶ الرابط: {movie.video_url}</Text>
      ) : null}

      {user ? (
        <Pressable style={styles.favBtn} onPress={toggleFavorite} disabled={fav === 'loading'}>
          <Text style={styles.favText}>{fav === 'done' ? '✓ تم' : '🤍 مفضلة'}</Text>
        </Pressable>
      ) : (
        <Text style={styles.guest}>سجّل الدخول لإضافة الفيلم للمفضلة</Text>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  hero: { width: '100%', aspectRatio: 16 / 9, borderRadius: 12, backgroundColor: '#26262f' },
  title: { color: colors.text, fontSize: 24, fontWeight: '800', marginTop: 14 },
  sub: { color: colors.muted, fontSize: 15, marginTop: 4 },
  meta: { color: colors.muted, fontSize: 14, marginTop: 8 },
  genres: { color: colors.accent, fontSize: 13, marginTop: 8 },
  desc: { color: '#ddd', fontSize: 15, lineHeight: 24, marginTop: 16 },
  video: { color: colors.muted, fontSize: 13, marginTop: 16 },
  favBtn: { backgroundColor: colors.accent, borderRadius: 10, padding: 14, alignItems: 'center', marginTop: 24 },
  favText: { color: '#fff', fontWeight: '700', fontSize: 16 },
  guest: { color: colors.muted, textAlign: 'center', marginTop: 24 },
  empty: { color: colors.muted, textAlign: 'center', marginTop: 60 },
});
