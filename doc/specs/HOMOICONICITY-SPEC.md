# Specification: Homoiconicity and Higher-Order Obligations for L4

**Status:** Draft
**Issue:** TBD
**Related:** `regulative.md` (conceptual background), `regulative-spec.org`, `PATTERN-MATCHING-SPEC.md`

## Executive Summary

This specification proposes extending L4's regulative rule syntax to support **obligations as first-class values**. This enables legal patterns like novation netting (IFEMA Section 3.3), where obligations can be dynamically created, canceled, combined, and transformed - operations that current L4 cannot express because obligations are treated as static state machine nodes rather than manipulable data.

The core insight is that legal instruments frequently treat obligations themselves as objects of discourse: they can be assigned, transferred, netted, novated, discharged, or converted. A language for computational law must support this level of abstraction.

## Motivation

### The Novation Problem: IFEMA Section 3.3

IFEMA 1997 Section 3.3(a) states:

> "If the Parties enter into an FX Transaction through a pair of Novation Netting Offices giving rise to a Currency Obligation for the same Value Date and in the same Currency as a then existing Currency Obligation between the same pair of Novation Netting Offices, then **immediately upon entering into such FX Transaction, each such Currency Obligation shall automatically and without further action be individually canceled and simultaneously replaced by a new Currency Obligation**..."

This single sentence requires L4 to express:

1. **Pattern matching on obligations** - identifying obligations that share currency, value date, and office pair
2. **Automatic cancellation** - obligations cease to exist without explicit party action
3. **Automatic creation** - a new obligation springs into existence
4. **Netting arithmetic** - the new obligation amount is computed from canceled obligations
5. **All happening simultaneously** - no intermediate states

Current L4 regulative syntax cannot express this because:

- Obligations are **syntax** (AST nodes in `PARTY p MUST action`), not **values** that can be inspected, filtered, or transformed
- There is no mechanism to refer to "all obligations matching criteria X"
- There is no mechanism to "cancel" an obligation programmatically
- There is no mechanism to "create" an obligation as the result of a function

### Broader Legal Patterns Requiring First-Class Obligations

Novation is just one instance of a broader pattern. Legal instruments frequently:

| Pattern | Description | Example |
|---------|-------------|---------|
| **Novation** | Replace existing obligations with new ones | IFEMA 3.3, ISDA Close-out |
| **Assignment** | Transfer obligations to third parties | Debt assignment, factoring |
| **Set-off** | Cancel mutual obligations | Bankruptcy set-off rights |
| **Subrogation** | Substitute one obligee for another | Insurance subrogation |
| **Conversion** | Transform one type of obligation into another | Convertible notes, warrants |
| **Discharge** | Extinguish obligations by performance or agreement | Payment, release agreements |
| **Acceleration** | Make future obligations immediately due | Loan default acceleration |
| **Modification** | Change terms of existing obligations | Loan restructuring |

All of these require treating obligations as first-class values that can be:
- Passed as arguments to functions
- Returned from functions
- Stored in data structures (lists, maps)
- Created and destroyed dynamically
- Pattern matched and filtered
- Composed (combined, split, netted)

### The Homoiconicity Connection

The `regulative.md` document identifies this need under "Homoiconicity, Introspection, Reflection, Reification":

> "Annoyingly, some rules are phrased in a way that blurs the boundary between object level and assertion level: 'If any rule in this section would cause undue hardship as a result of tight deadlines, the Commissioner may, upon application, extend deadlines at his discretion.'"

This is exactly the pattern: a rule that refers to other rules as data, inspects their properties (deadlines), and modifies them (extends). The legal text treats rules as first-class objects.

## Requirements

### R1: Obligations as Values

Obligations must be representable as L4 values with a concrete type:

```
Obligation : Type
```

An obligation value should capture:
- The obligor (who must perform)
- The obligee (who is owed performance)
- The action to be performed
- Temporal bounds (deadline, earliest permitted time)
- The current state (pending, performed, breached, discharged)
- Provenance (which rule or transaction created it)

### R2: Collections of Obligations

L4 must support:
- `LIST OF Obligation` - ordered collections
- Filtering: select obligations matching criteria
- Aggregation: sum amounts, count obligations
- Grouping: group by currency, value date, counterparty

### R3: Obligation Creation

L4 must support creating new obligations programmatically:

```
createObligation : Party -> Party -> Action -> Deadline -> Obligation
```

This is the "reification" direction: turning rule specifications into runtime values.

### R4: Obligation Cancellation/Discharge

L4 must support marking obligations as discharged:

```
discharge : Obligation -> DischargeReason -> DischargedObligation
cancel : Obligation -> CancellationReason -> CancelledObligation
```

### R5: Obligation Introspection

L4 must support inspecting obligation properties:

```
obligor : Obligation -> Party
obligee : Obligation -> Party
amount : Obligation -> Number  (where applicable)
deadline : Obligation -> Date
status : Obligation -> ObligationStatus
```

### R6: Obligation Composition

L4 must support combining obligations:

```
net : Obligation -> Obligation -> NettingResult
combine : LIST OF Obligation -> Obligation
split : Obligation -> Number -> (Obligation, Obligation)
```

### R7: Automatic Effects

L4 must support rules that automatically create, cancel, or modify obligations when conditions are met - without requiring explicit party action:

> "automatically and without further action"

This is distinct from `PARTY p MUST ...` which describes what a party should do. Automatic effects describe what happens to the legal state itself.

### R8: Type Safety

All obligation operations must be type-checked:
- Cannot net obligations in different currencies
- Cannot assign obligations to incompatible parties
- Cannot discharge already-discharged obligations

## Proposed Syntax

### Obligation Type Declaration

```l4
-- Obligations become a built-in or declarable type
DECLARE Obligation OF ActionType HAS
    obligor  IS A Party
    obligee  IS A Party
    action   IS AN ActionType
    deadline IS A DATE
    status   IS AN ObligationStatus

DECLARE ObligationStatus IS ONE OF
    Pending
    Performed  HAS performedAt IS A DATE
    Breached   HAS breachedAt IS A DATE
    Discharged HAS reason IS A DischargeReason
    Cancelled  HAS reason IS A CancellationReason
```

### Obligation Literals / Constructors

```l4
-- Creating an obligation value (reification)
OBLIGATION
    FROM partyA
    TO partyB
    DO DeliverCurrency USD 1000000
    BY DATE_FROM_DMY 20 1 2025
```

Or equivalently using record syntax:

```l4
Obligation WITH
    obligor IS partyA
    obligee IS partyB
    action IS DeliverCurrency USD 1000000
    deadline IS DATE_FROM_DMY 20 1 2025
    status IS Pending
```

### Automatic Effect Rules

A new rule form for automatic effects that happen "without further action":

```l4
-- When conditions are met, effects happen automatically
§ `Novation Netting`
AUTOMATICALLY
  WHEN `new transaction entered` newTxn
   AND `matching obligations exist` newTxn existingObligations
  THEN
   CANCEL ALL `matching obligations` newTxn existingObligations
   CREATE `novated obligation` newTxn existingObligations
```

Alternative syntax using `UPON` with automatic semantics:

```l4
§ `Novation Netting Effect`
UPON `FX Transaction entered` txn
  WHERE `novation netting applies` txn
EFFECT
  FOR EACH obl IN `matching currency obligations` txn
    CANCEL obl
    WITH REASON NovationNetting
  END
  CREATE OBLIGATION
    FROM `net obligor` txn matchingObls
    TO `net obligee` txn matchingObls
    DO DeliverCurrency (`netted currency` txn) (`netted amount` txn matchingObls)
    BY txn's valueDate
```

### Collection Operations

```l4
-- Filter obligations
GIVEN obligations IS A LIST OF Obligation
      currency IS A Currency
      valueDate IS A DATE
GIVETH A LIST OF Obligation
`matching obligations for netting` MEANS
    FILTER obligations BY
        obl's action's currency EQUALS currency
        AND obl's deadline EQUALS valueDate

-- Aggregate amounts
GIVEN obligations IS A LIST OF Obligation
GIVETH A NUMBER
`total amount payable` MEANS
    SUM (MAP `obligation amount` obligations)

-- Group by currency
GIVEN obligations IS A LIST OF Obligation
GIVETH A LIST OF (Currency, LIST OF Obligation)
`group by currency` MEANS
    GROUP obligations BY (obl's action's currency)
```

### Netting Operations

```l4
-- Net two opposing obligations
GIVEN obl1 IS AN Obligation
      obl2 IS AN Obligation
GIVETH A NettingResult
`net obligations` MEANS
    IF `same currency and date` obl1 obl2
    THEN
      IF `same direction` obl1 obl2
      THEN CombinedObligation (`combine amounts` obl1 obl2)
      ELSE
        CONSIDER `compare amounts` obl1 obl2
        WHEN obl1 GREATER THEN NetResult (residual obl1 obl2) CANCELLED obl2
        WHEN obl2 GREATER THEN NetResult CANCELLED obl1 (residual obl2 obl1)
        WHEN EQUAL THEN BothCancelled obl1 obl2
    ELSE CannotNet "Currency or date mismatch"
```

### Powers Over Obligations

**Definition:** A power is the higher-order permission to create new lower-order deontic relations.

This captures the key distinction: while obligations are first-order deontic relations (A must/may/must-not do X), powers are second-order - they are permissions to bring new first-order relations into existence. A party with a power doesn't merely have permission to perform an action; they have permission to create, modify, or extinguish obligations themselves.

Building on `regulative-powers.l4`, powers can now operate on obligations:

```l4
-- A party with power to modify obligations
GIVEN creditor IS A Party
      debtor IS A Party
      obl IS AN Obligation
PARTY creditor
  MAY POWER
    MODIFY obl
    SUCH THAT obl's deadline BECOMES (obl's deadline) PLUS 30 DAYS
```

## Semantics

### Evaluation Model Changes

#### From Static to Dynamic Obligation Tracking

Current L4 treats regulative rules as a static labeled transition system compiled from source. The proposed extension requires a **runtime obligation registry**:

```
type ObligationRegistry = Map ObligationId Obligation

data EvalState = MkEvalState
  { esObligations :: ObligationRegistry
  , esTrace :: [Event]
  , esTime :: Time
  }
```

Obligations are created, modified, and removed during evaluation:

```haskell
createObligation :: Obligation -> EvalM ObligationId
createObligation obl = do
  id <- freshId
  modify (\s -> s { esObligations = Map.insert id obl (esObligations s) })
  return id

cancelObligation :: ObligationId -> CancellationReason -> EvalM ()
cancelObligation id reason = do
  modify (\s -> s { esObligations =
    Map.adjust (\o -> o { status = Cancelled reason }) id (esObligations s) })
```

#### Automatic Effect Evaluation

When an event occurs (e.g., new transaction entered), the evaluator:

1. Checks all `AUTOMATICALLY WHEN` rules for matching conditions
2. For rules where conditions match, executes the `THEN` effects
3. Effects may cancel/create/modify obligations
4. All effects within one rule happen atomically (no intermediate states)

```haskell
evalAutomaticEffects :: Event -> EvalM ()
evalAutomaticEffects event = do
  rules <- getAutomaticRules
  forM_ rules $ \rule -> do
    matches <- evalCondition event (ruleCondition rule)
    when matches $ do
      withAtomicEffects $ evalEffects (ruleEffects rule)
```

#### Obligation Introspection in Conditions

Conditions can now reference the obligation registry:

```l4
-- Reference existing obligations in conditions
WHEN EXISTS obl IN currentObligations
     WHERE obl's obligor EQUALS partyA
       AND obl's currency EQUALS USD
```

### Type System Implications

#### Obligation as a Parameterized Type

Obligations should be parameterized by their action type for type safety:

```l4
Obligation : ActionType -> Type

-- Type-safe: currency obligations can only net with currency obligations
netCurrencyObligations :
    Obligation DeliverCurrency ->
    Obligation DeliverCurrency ->
    NettingResult DeliverCurrency
```

#### Effect Typing

Effects that create/cancel obligations need effect typing to track what changes:

```haskell
data Effect
  = CreateObligation Obligation
  | CancelObligation ObligationId CancellationReason
  | ModifyObligation ObligationId (Obligation -> Obligation)

-- A rule's effect type signature
type AutoRule = Condition -> [Effect]
```

#### Power Typing

Powers over obligations form a hierarchy:

```l4
DECLARE Power OF TargetType IS ONE OF
    -- Power to create obligations of type T
    CreatePower  HAS targetType IS A Type
    -- Power to cancel obligations
    CancelPower  HAS scope IS A ObligationFilter
    -- Power to modify obligation properties
    ModifyPower  HAS property IS A PropertyName, newValue IS AN Expr
    -- Power to delegate powers to others
    DelegatePower HAS delegatedPower IS A Power
```

### Relationship to Existing Constructs

#### HENCE/LEST Still Work

Traditional `HENCE`/`LEST` clauses still function for describing obligations parties must fulfill. The new constructs handle **automatic effects** that happen regardless of party action.

```l4
-- Traditional: party must perform, or face consequences
PARTY buyer
MUST pay amount
WITHIN 30 DAYS
HENCE `payment received`
LEST `payment default`

-- New: automatic effect, no party action required
AUTOMATICALLY
WHEN `30 days elapsed` AND NOT `payment received`
THEN
  CREATE OBLIGATION
    FROM buyer
    TO seller
    DO `pay penalty` (amount * 0.1)
    BY 60 DAYS
```

#### State Variables Still Work

The `PUT`/`GET` state variable mechanism in `regulative.md` can coexist:

```l4
-- Update counter when obligation created
AUTOMATICALLY
WHEN `new obligation created` obl
THEN
  PUT transactionCount = transactionCount + 1
```

#### Powers Compose with Obligations

From `regulative-powers.l4`, powers can now target obligations:

```l4
-- President can empower officers to create obligations
PARTY president
MAY POWER
  GRANT officer
  POWER TO CREATE OBLIGATION
    FROM citizen
    DO `pay fine` amount
```

## Implementation Considerations

### Phase 1: Obligation Values (Foundation)

1. **Add `Obligation` type to type system**
   - Parameterized by action type
   - Include all required fields (obligor, obligee, action, deadline, status)

2. **Add obligation literals/constructors**
   - Parser support for `OBLIGATION FROM ... TO ... DO ... BY ...`
   - Type checking for obligation construction

3. **Add obligation introspection**
   - Field accessors (`obl's obligor`, etc.)
   - Status checks (`obl IS Pending`, etc.)

**Estimated effort:** ~500 LOC parser, ~300 LOC type checker, ~200 LOC evaluator

### Phase 2: Obligation Collections

1. **Collection operations**
   - `FILTER obligations BY condition`
   - `MAP function obligations`
   - `SUM/COUNT` aggregations
   - `GROUP BY` operations

2. **Obligation registry in runtime state**
   - Track active obligations
   - Query obligations by criteria

**Estimated effort:** ~400 LOC

### Phase 3: Automatic Effects

1. **New `AUTOMATICALLY WHEN ... THEN ...` syntax**
   - Parser support
   - Distinct from party obligations

2. **Effect evaluation**
   - `CREATE`, `CANCEL`, `MODIFY` primitives
   - Atomic effect execution
   - Condition checking against current state

3. **Integration with event system**
   - Trigger automatic rules on events
   - Handle obligation lifecycle events

**Estimated effort:** ~800 LOC

### Phase 4: Type Safety for Effects

1. **Effect typing**
   - Track what effects a rule can have
   - Validate effect compatibility

2. **Power typing over obligations**
   - Which parties can create/cancel/modify which obligations
   - Power delegation chains

**Estimated effort:** ~600 LOC

## Examples

### Example 1: IFEMA Novation Netting (Section 3.3)

```l4
§ `IFEMA 3.3 Novation Netting`

-- Type representing the netting configuration
DECLARE NovationContext HAS
    obligationRegistry IS A LIST OF CurrencyObligation
    novationOffices    IS A LIST OF OfficePair

-- Check if two obligations can be novated
GIVEN obl1 IS A CurrencyObligation
      obl2 IS A CurrencyObligation
GIVETH A BOOLEAN
`can novate` MEANS
    `same currency` obl1 obl2
    AND `same value date` obl1 obl2
    AND `matching office pair` obl1 obl2

-- Calculate net obligation from a list of obligations
GIVEN obligations IS A LIST OF CurrencyObligation
      partyA IS A Party
      partyB IS A Party
GIVETH A MAYBE CurrencyObligation
`net result` MEANS
    LET partyAOwes = `sum amounts where obligor` obligations partyA
        partyBOwes = `sum amounts where obligor` obligations partyB
        netAmount = ABS (partyAOwes - partyBOwes)
    IN
    IF netAmount EQUALS 0
    THEN NOTHING  -- "no new Currency Obligation shall arise"
    ELSE JUST (OBLIGATION
        FROM (IF partyAOwes > partyBOwes THEN partyA ELSE partyB)
        TO (IF partyAOwes > partyBOwes THEN partyB ELSE partyA)
        DO DeliverCurrency (obligations's HEAD's currency) netAmount
        BY (obligations's HEAD's valueDate))

-- The automatic novation effect
§ `Automatic Novation`
AUTOMATICALLY
  WHEN `FX Transaction entered` txn
   AND `novation netting applies` txn
   AND matchingObls = `find matching obligations` txn currentObligations
   AND NOT (matchingObls IS EMPTY)
  THEN
    -- Cancel all matching obligations
    FOR EACH obl IN matchingObls
      CANCEL obl WITH REASON (NovatedBy txn)
    END
    -- Create the new netted obligation (if any)
    CONSIDER `net result` (txn's obligation FOLLOWED BY matchingObls)
              txn's buyer txn's seller
    WHEN JUST newObl THEN CREATE newObl
    WHEN NOTHING THEN SKIP  -- amounts equal, no new obligation
```

### Example 2: Debt Set-Off

```l4
§ `Mutual Debt Set-Off`

-- When both parties owe each other, obligations can be set off
AUTOMATICALLY
  WHEN `set-off election made` partyA
   AND oblAtoB = `obligations from to` partyA partyB currentObligations
   AND oblBtoA = `obligations from to` partyB partyA currentObligations
   AND NOT (oblAtoB IS EMPTY)
   AND NOT (oblBtoA IS EMPTY)
  THEN
    LET setOffAmount = MIN (`total amount` oblAtoB) (`total amount` oblBtoA)
    IN
    -- Reduce or cancel obligations in both directions
    FOR EACH obl IN oblAtoB
      IF obl's amount <= remainingSetOff
      THEN CANCEL obl WITH REASON SetOff
      ELSE MODIFY obl SET amount = obl's amount - remainingSetOff
    END
    FOR EACH obl IN oblBtoA
      -- Symmetric reduction
      ...
    END
```

### Example 3: Loan Acceleration

```l4
§ `Loan Acceleration on Default`

-- All future installments become immediately due on default
AUTOMATICALLY
  WHEN `event of default` borrower
   AND futureObls = `future installments` borrower currentObligations
  THEN
    FOR EACH obl IN futureObls
      MODIFY obl SET deadline = TODAY
    END
    -- Optionally, consolidate into single obligation
    CREATE OBLIGATION
      FROM borrower
      TO lender
      DO PayAmount (`total amount` futureObls)
      BY TODAY PLUS 5 DAYS
    FOR EACH obl IN futureObls
      CANCEL obl WITH REASON AcceleratedInto newObl
    END
```

### Example 4: Power to Extend Deadlines

```l4
§ `Commissioner's Power to Extend Deadlines`

-- The Commissioner can extend deadlines causing undue hardship
GIVEN rule IS A Rule
GIVETH A BOOLEAN
`would cause undue hardship` MEANS
    EXISTS obl IN `obligations from rule` rule
    WHERE (`days until` obl's deadline) < 5

PARTY Commissioner
  MAY POWER
    WHEN `application for extension` applicant rule
     AND `would cause undue hardship` rule
    THEN
      FOR EACH obl IN `obligations from rule` rule
        WHERE obl's obligor EQUALS applicant
        MODIFY obl SET deadline = obl's deadline PLUS extensionDays
```

## Comparison with Other Approaches

### Process Algebras (CSP, Pi-Calculus)

Process algebras model concurrent communicating processes but lack:
- Native notion of obligations/duties
- Temporal deadlines
- Automatic transformations on the process structure itself

L4's approach differs by making obligations (not processes) the primitive, with deadlines and automatic effects built-in.

### Smart Contract Languages (Solidity, Plutus)

Smart contracts can manipulate state but:
- Focus on asset transfers, not obligations
- Lack deontic modalities (must/may/must-not)
- No native support for obligation netting/novation

L4's approach maintains the deontic dimension while adding the ability to manipulate obligations as data.

### Contract Languages (CSL, CL)

Hvitved's CSL and similar contract languages:
- Model contracts as traces
- Support composition (AND, OR, THEN)
- But contracts are syntax, not runtime values

L4's extension adds the crucial ability to inspect and transform contracts/obligations during execution.

## Open Questions

### Q1: Obligation Identity

When obligations are created, modified, and netted, what is their identity?

- **Option A:** Obligations have unique IDs; netting creates new ID
- **Option B:** Obligations can be "merged" preserving original IDs
- **Option C:** Identity is determined by content (structural equality)

**Recommendation:** Option A - explicit IDs with clear provenance tracking. The IFEMA language ("individually canceled and simultaneously replaced") suggests distinct before/after identity.

### Q2: Atomicity Boundaries

How are effects grouped atomically?

- **Option A:** All effects in one `THEN` block are atomic
- **Option B:** Each individual effect is atomic
- **Option C:** User-specified transaction boundaries

**Recommendation:** Option A - all effects in one automatic rule fire atomically. This matches the IFEMA "simultaneously" requirement.

### Q3: Effect Ordering

When multiple automatic rules could fire, what order?

- **Option A:** Specified priority order
- **Option B:** Confluent (order doesn't matter)
- **Option C:** Non-deterministic (any order)

**Recommendation:** Require confluence where possible; specify priority for non-confluent cases. Compiler should warn about potential non-confluence.

### Q4: Visibility of Pending Changes

During rule execution, do later effects see earlier effects?

- **Option A:** Yes - sequential visibility within rule
- **Option B:** No - all effects see pre-rule state

**Recommendation:** Option A - effects within a rule see previous effects. This allows dependent effects (e.g., cancel then create replacement).

## Future Extensions

### Obligation Templates

Parameterized obligation patterns that can be instantiated:

```l4
TEMPLATE MonthlyPayment (debtor, creditor, amount, dayOfMonth) IS
    OBLIGATION
      FROM debtor
      TO creditor
      DO PayAmount amount
      BY dayOfMonth OF EACH MONTH
```

### Obligation Constraints

Invariants that must hold across all obligations:

```l4
CONSTRAINT `no circular obligations`
  FOR ALL obl IN obligations
    obl's obligor NOT IN `transitive obligees` obl
```

### Formal Verification of Effects

Prove properties about automatic effects:

```l4
-- After novation, total exposure is unchanged
ASSERT FOR ALL txn IN transactions
  `total exposure before` txn + txn's amount
  EQUALS `total exposure after` txn
```

## References

- IFEMA 1997 Master Agreement, Section 3.3 (Novation Netting)
- Hvitved, T. (2012). Contract Formalisation and Modular Implementation of Domain-Specific Languages. PhD Thesis.
- Prisacariu, C. & Schneider, G. (2012). A Dynamic Deontic Logic for Complex Contracts.
- `regulative.md`: L4 regulative rule design notes
- `regulative-spec.org`: L4 regulative rule specification
- `regulative-powers.l4`: Powers vs. obligations experiments
- Hohfeld, W.N. (1913). Fundamental Legal Conceptions as Applied in Judicial Reasoning.
