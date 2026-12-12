import { useState } from 'react';
import { Check, ShoppingBag, Zap } from 'lucide-react';
import type { Product } from '../types';

interface ProductCardProps {
  product: Product;
  onAddToCart: (productId: string, variantId: string) => Promise<void> | void;
  onCheckoutNow: (productId: string, variantId: string) => Promise<void> | void;
  onCardClick?: (productId: string) => void;
  compact?: boolean;
}

export function ProductCard({
  product,
  onAddToCart,
  onCheckoutNow,
  onCardClick,
  compact = false,
}: ProductCardProps) {
  const firstInStock = product.variants.find((v) => v.in_stock) || product.variants[0];
  const [selectedVariantId, setSelectedVariantId] = useState<string>(firstInStock?.id || '');
  const [busy, setBusy] = useState<'add' | 'checkout' | null>(null);
  const [addedFlash, setAddedFlash] = useState(false);

  const selectedVariant =
    product.variants.find((v) => v.id === selectedVariantId) || firstInStock;
  const activePrice = selectedVariant ? selectedVariant.price : product.price;
  const stockQty = selectedVariant ? selectedVariant.inventory_qty : product.total_inventory;
  const isAvailable = Boolean(selectedVariant ? selectedVariant.in_stock : product.in_stock);

  const handleAdd = async () => {
    if (!selectedVariant || !isAvailable) return;
    onCardClick?.(product.id);
    setBusy('add');
    try {
      await onAddToCart(product.id, selectedVariant.id);
      setAddedFlash(true);
      setTimeout(() => setAddedFlash(false), 1400);
    } finally {
      setBusy(null);
    }
  };

  const handleBuyNow = async () => {
    if (!selectedVariant || !isAvailable) return;
    onCardClick?.(product.id);
    setBusy('checkout');
    try {
      await onCheckoutNow(product.id, selectedVariant.id);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] overflow-hidden flex flex-col">
      <div className="relative bg-[var(--bg-elevated)]">
        <img
          src={product.image_svg_uri}
          alt={product.title}
          className={`w-full object-cover ${compact ? 'h-28' : 'h-36'}`}
          onClick={() => onCardClick?.(product.id)}
        />
        <span
          className={`absolute top-2 right-2 text-[11px] font-medium px-2 py-0.5 rounded-full backdrop-blur-sm ${
            !isAvailable
              ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
              : stockQty <= 5
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
          }`}
        >
          {!isAvailable
            ? 'Out of Stock'
            : stockQty <= 5
              ? `Low Stock (${stockQty})`
              : `In Stock (${stockQty})`}
        </span>
      </div>

      <div className="p-3 flex flex-col gap-2 flex-1">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h4 className="text-sm font-semibold leading-snug truncate">{product.title}</h4>
            <p className="text-[11px] text-[var(--text-muted)] font-mono mt-0.5">
              {selectedVariant?.sku || product.handle}
            </p>
          </div>
          <div className="text-right shrink-0">
            <div className="text-sm font-semibold text-emerald-400">
              ${activePrice.toFixed(2)}
            </div>
            {product.compare_at_price && product.compare_at_price > activePrice && (
              <div className="text-[11px] text-[var(--text-muted)] line-through">
                ${product.compare_at_price.toFixed(2)}
              </div>
            )}
          </div>
        </div>

        <select
          aria-label={`Variant for ${product.title}`}
          value={selectedVariantId}
          onChange={(e) => {
            setSelectedVariantId(e.target.value);
            onCardClick?.(product.id);
          }}
          className="input-field w-full py-1.5 text-xs"
        >
          {product.variants.map((v) => (
            <option key={v.id} value={v.id} disabled={!v.in_stock}>
              {v.title} — ${v.price.toFixed(2)} {v.in_stock ? `(${v.inventory_qty} left)` : '(Sold Out)'}
            </option>
          ))}
        </select>

        <div className="flex gap-2 mt-auto pt-1">
          <button
            type="button"
            disabled={!isAvailable || busy !== null}
            onClick={handleAdd}
            className="btn-secondary flex-1 flex items-center justify-center gap-1.5 py-1.5 text-xs"
          >
            {addedFlash ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <ShoppingBag className="w-3.5 h-3.5" />}
            {addedFlash ? 'Added' : busy === 'add' ? 'Adding...' : 'Add to Cart'}
          </button>
          <button
            type="button"
            disabled={!isAvailable || busy !== null}
            onClick={handleBuyNow}
            className="btn-primary flex-1 flex items-center justify-center gap-1.5 py-1.5 text-xs"
          >
            <Zap className="w-3.5 h-3.5" />
            {busy === 'checkout' ? 'Working...' : 'Checkout Now'}
          </button>
        </div>
      </div>
    </div>
  );
}
