import { describe, expect, it } from 'vitest'
import { validateSetup, type SetupValues } from './validation'

const values = (overrides: Partial<SetupValues> = {}): SetupValues => ({
  buyerName: '', sellerName: '', buyerLanguage: 'en', sellerLanguage: 'hi',
  product: '', quantity: '', unit: '', startingPrice: '', priceSource: '', ...overrides,
})

describe('optional trading details during setup', () => {
  it('allows all trading details to remain genuinely unknown', () => {
    const result = validateSetup(values())
    expect(result.errors).toEqual({})
    expect(result.normalized).toMatchObject({ product: null, quantity: null, unit: null })
  })

  it('allows product only', () => {
    const result = validateSetup(values({ product: 'Onions' }))
    expect(result.errors).toEqual({})
    expect(result.normalized).toMatchObject({ product: 'Onions', quantity: null, unit: null })
  })

  it('allows product and quantity without a unit', () => {
    const result = validateSetup(values({ product: 'Onions', quantity: '12.5' }))
    expect(result.errors).toEqual({})
    expect(result.normalized).toMatchObject({ product: 'Onions', quantity: 12.5, unit: null })
  })

  it('preserves populated product, quantity and unit', () => {
    const result = validateSetup(values({ product: 'Onions', quantity: '12.5', unit: 'kg' }))
    expect(result.errors).toEqual({})
    expect(result.normalized).toMatchObject({ product: 'Onions', quantity: 12.5, unit: 'kg' })
  })

  it('still rejects malformed values when an optional field is filled in', () => {
    expect(validateSetup(values({ quantity: '-2' })).errors.quantity).toBeTruthy()
    expect(validateSetup(values({ product: 'x'.repeat(61) })).errors.product).toBeTruthy()
  })
})
